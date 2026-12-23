"""Dual-backend local VisionPsy2 client (--backend llama_cpp | transformers).

Strictly enforces official QVAC VisionPsy2-850M / 490M guidelines:
  - Image ALWAYS placed BEFORE text prompt
  - enable_thinking=False
  - temperature=0.0 (deterministic greedy decoding)
  - Zero cloud API calls; 100% local execution
"""

from __future__ import annotations

import base64
import io
import os
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import httpx
import psutil
from PIL import Image

BackendName = Literal["llama_cpp", "transformers"]


@dataclass
class VlmResponse:
    text: str
    latency_ms: int
    backend: BackendName
    model_name: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    server_rss_mb: float | None = None


def _encode_image_data_uri(image_path: Path, max_width: int | None = None) -> tuple[str, tuple[int, int]]:
    with Image.open(image_path) as im:
        rgb = im.convert("RGB")
        if max_width and rgb.width > max_width:
            new_h = max(1, int(round(rgb.height * (max_width / rgb.width))))
            rgb = rgb.resize((max_width, new_h), Image.Resampling.LANCZOS)
        size = rgb.size
        buf = io.BytesIO()
        rgb.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}", size


def _clean_vlm_text(raw: str) -> str:
    # Strip any residual thinking block if emitted
    cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE)
    return cleaned.strip()


class LlamaServerManager:
    """Lifecycle manager for portable local llama-server.exe process."""

    def __init__(
        self,
        server_bin: Path,
        model_path: Path,
        mmproj_path: Path,
        host: str = "127.0.0.1",
        port: int = 8081,
        threads: int | None = None,
        ctx_size: int = 4096,
    ) -> None:
        self.server_bin = Path(server_bin)
        self.model_path = Path(model_path)
        self.mmproj_path = Path(mmproj_path)
        self.host = host
        self.port = port
        self.threads = threads or min(8, os.cpu_count() or 4)
        self.ctx_size = ctx_size
        self.proc: subprocess.Popen[bytes] | None = None
        self._log_handle: Any = None
        log_dir = Path(__file__).resolve().parent.parent / "bin" / "llama-cpp"
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            self._log_path = log_dir / f"llama-server-{port}.log"
        except OSError:
            self._log_path = Path(tempfile.gettempdir()) / f"pixelgate-llama-server-{port}.log"
        self.base_url = f"http://{host}:{port}"

    def start(self, startup_timeout_sec: float = 90.0) -> None:
        if not self.server_bin.exists():
            raise FileNotFoundError(f"llama-server binary not found: {self.server_bin}")
        if not self.model_path.exists() or not self.mmproj_path.exists():
            raise FileNotFoundError(
                f"Model or mmproj missing: {self.model_path} / {self.mmproj_path}"
            )

        cmd = [
            str(self.server_bin),
            "-m",
            str(self.model_path),
            "--mmproj",
            str(self.mmproj_path),
            "--host",
            self.host,
            "--port",
            str(self.port),
            "--threads",
            str(self.threads),
            "--ctx-size",
            str(self.ctx_size),
            "--jinja",
            "--reasoning",
            "off",
            "--reasoning-budget",
            "0",
        ]
        self._log_handle = self._log_path.open("wb")
        self.proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=self._log_handle,
        )

        deadline = time.time() + startup_timeout_sec
        with httpx.Client(timeout=3.0) as client:
            while time.time() < deadline:
                if self.proc.poll() is not None:
                    self._close_log()
                    err = self._log_path.read_text(encoding="utf-8", errors="replace") if self._log_path.exists() else ""
                    raise RuntimeError(
                        f"llama-server exited prematurely (code {self.proc.returncode}): {err[-800:]}"
                    )
                try:
                    r = client.get(f"{self.base_url}/health")
                    if r.status_code == 200:
                        data = r.json()
                        if data.get("status") in ("ok", "ready", None):
                            return
                except Exception:
                    pass
                time.sleep(0.5)

        self.stop()
        raise TimeoutError(f"llama-server did not become healthy within {startup_timeout_sec}s")

    def rss_mb(self) -> float | None:
        if not self.proc or self.proc.poll() is not None:
            return None
        try:
            return round(psutil.Process(self.proc.pid).memory_info().rss / (1024 * 1024), 1)
        except Exception:
            return None

    def _close_log(self) -> None:
        if self._log_handle is not None:
            try:
                self._log_handle.close()
            except Exception:
                pass
            self._log_handle = None

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=8.0)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
        self._close_log()


class VisionPsyClient:
    """Unified dual-backend client for QVAC VisionPsy2-850M and 490M."""

    def __init__(
        self,
        backend: BackendName = "llama_cpp",
        base_url: str = "http://127.0.0.1:8081",
        model_name: str = "qvac/VisionPsy2-850M-GGUF",
        hf_model_id: str = "qvac/VisionPsy2-850M",
        server_manager: LlamaServerManager | None = None,
        timeout_sec: float = 120.0,
    ) -> None:
        self.backend: BackendName = backend
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.hf_model_id = hf_model_id
        self.server_manager = server_manager
        self.timeout_sec = timeout_sec
        self._tf_processor: Any = None
        self._tf_model: Any = None

    def _ensure_transformers_loaded(self) -> None:
        if self._tf_model is not None:
            return
        # Stock transformers only — NO trust_remote_code required for Qwen3_5ForConditionalGeneration
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self._tf_processor = AutoProcessor.from_pretrained(self.hf_model_id)
        dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
        dev_map = "auto" if torch.cuda.is_available() else None
        try:
            self._tf_model = AutoModelForImageTextToText.from_pretrained(
                self.hf_model_id,
                dtype=dtype,
                device_map=dev_map,
            )
        except TypeError:
            self._tf_model = AutoModelForImageTextToText.from_pretrained(
                self.hf_model_id,
                torch_dtype=dtype,
                device_map=dev_map,
            )
        self._tf_model.eval()

    def ask_image(
        self,
        image_path: Path,
        prompt: str,
        max_tokens: int = 64,
        max_width: int | None = None,
    ) -> VlmResponse:
        """Query local VisionPsy2 with image BEFORE text and enable_thinking=False."""
        t0 = time.perf_counter()
        if self.backend == "transformers":
            return self._ask_transformers(image_path, prompt, max_tokens, max_width, t0)
        return self._ask_llama_cpp(image_path, prompt, max_tokens, max_width, t0)

    def _ask_llama_cpp(
        self,
        image_path: Path,
        prompt: str,
        max_tokens: int,
        max_width: int | None,
        t0: float,
    ) -> VlmResponse:
        data_uri, _ = _encode_image_data_uri(image_path, max_width=max_width)
        payload: dict[str, Any] = {
            "model": self.model_name,
            "temperature": 0.0,
            "top_p": 1.0,
            "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False},
            "messages": [
                {
                    "role": "user",
                    "content": [
                        # CRITICAL: Image strictly BEFORE text per official QVAC VisionPsy2 usage!
                        {"type": "image_url", "image_url": {"url": data_uri}},
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
        }
        with httpx.Client(timeout=self.timeout_sec) as client:
            resp = client.post(f"{self.base_url}/v1/chat/completions", json=payload)
            resp.raise_for_status()
            data = resp.json()

        raw_content = data["choices"][0]["message"].get("content", "")
        cleaned = _clean_vlm_text(raw_content)
        latency_ms = int(round((time.perf_counter() - t0) * 1000))
        usage = data.get("usage") or {}
        rss = self.server_manager.rss_mb() if self.server_manager else None
        return VlmResponse(
            text=cleaned,
            latency_ms=latency_ms,
            backend="llama_cpp",
            model_name=self.model_name,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            server_rss_mb=rss,
        )

    def _ask_transformers(
        self,
        image_path: Path,
        prompt: str,
        max_tokens: int,
        max_width: int | None,
        t0: float,
    ) -> VlmResponse:
        import torch

        self._ensure_transformers_loaded()
        with Image.open(image_path) as im:
            rgb = im.convert("RGB")
            if max_width and rgb.width > max_width:
                new_h = max(1, int(round(rgb.height * (max_width / rgb.width))))
                rgb = rgb.resize((max_width, new_h), Image.Resampling.LANCZOS)

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": rgb},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        inputs = self._tf_processor.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=True,
            return_tensors="pt",
            enable_thinking=False,
        )
        inputs = {k: v.to(self._tf_model.device) for k, v in inputs.items()}
        with torch.no_grad():
            generated = self._tf_model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                do_sample=False,
            )
        prompt_len = inputs["input_ids"].shape[1]
        trimmed = generated[:, prompt_len:]
        decoded = self._tf_processor.batch_decode(trimmed, skip_special_tokens=True)[0]
        latency_ms = int(round((time.perf_counter() - t0) * 1000))
        rss = round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
        return VlmResponse(
            text=_clean_vlm_text(decoded),
            latency_ms=latency_ms,
            backend="transformers",
            model_name=self.hf_model_id,
            prompt_tokens=int(prompt_len),
            completion_tokens=int(trimmed.shape[1]),
            server_rss_mb=rss,
        )
