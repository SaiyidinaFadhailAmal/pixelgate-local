"""Cross-platform setup script for llama.cpp CPU binary and official QVAC VisionPsy2 GGUF models.

Supports Windows (x64), Linux (x64/arm64), and macOS (arm64/x64):
  1. Official portable llama.cpp CPU release -> bin/llama-cpp/llama-server[.exe]
  2. Official qvac/VisionPsy2-850M-GGUF (Q4_K_M-imat + mmproj-q8) -> models/850m/
  3. Official qvac/VisionPsy2-490M-GGUF (Q4_K_M-imat + mmproj-q8) -> models/490m/
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import httpx
from huggingface_hub import list_repo_files

ROOT = Path(__file__).resolve().parent.parent
BIN_DIR = ROOT / "bin" / "llama-cpp"
MODELS_DIR = ROOT / "models"


def _curl_bin() -> str | None:
    if sys.platform == "win32":
        return shutil.which("curl.exe") or shutil.which("curl")
    return shutil.which("curl")


def _server_exe_name() -> str:
    return "llama-server.exe" if sys.platform == "win32" else "llama-server"


def find_llama_server() -> Path | None:
    if not BIN_DIR.exists():
        return None
    target = _server_exe_name()
    for p in BIN_DIR.rglob(target):
        if p.is_file():
            return p
    return None


def _preferred_asset_suffixes() -> tuple[str, ...]:
    mach = platform.machine().lower()
    is_arm = mach in ("arm64", "aarch64")
    if sys.platform == "win32":
        return ("win-cpu-x64.zip", "win-avx2-x64.zip", "win-x64.zip")
    if sys.platform == "darwin":
        if is_arm:
            return ("macos-arm64.tar.gz", "macos-arm64.zip")
        return ("macos-x64.tar.gz", "macos-x64.zip")
    # Linux
    if is_arm:
        return ("ubuntu-arm64.tar.gz", "ubuntu-arm64.zip", "linux-arm64.tar.gz")
    return ("ubuntu-x64.tar.gz", "ubuntu-x64.zip", "linux-x64.tar.gz")


def _fetch_json(url: str) -> object:
    curl = _curl_bin()
    if curl:
        res = subprocess.run(
            [
                curl,
                "-4",
                "-fsSL",
                "--retry",
                "5",
                "--retry-all-errors",
                "-H",
                "Accept: application/vnd.github+json",
                "-H",
                "User-Agent: pixelgate-local-setup",
                url,
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and res.stdout.strip():
            return json.loads(res.stdout)

    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        r = client.get(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "pixelgate-local-setup",
            },
        )
        r.raise_for_status()
        return r.json()


def _remote_content_length(url: str) -> int | None:
    curl = _curl_bin()
    if curl:
        head = subprocess.run(
            [curl, "-4", "-fsSLI", "--retry", "4", url],
            capture_output=True,
            text=True,
        )
        remote_size: int | None = None
        for line in head.stdout.splitlines():
            if line.lower().startswith("content-length:"):
                try:
                    remote_size = int(line.split(":", 1)[1].strip())
                except ValueError:
                    pass
        if remote_size is not None:
            return remote_size

    try:
        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            r = client.head(url)
            if r.status_code < 400 and "content-length" in r.headers:
                return int(r.headers["content-length"])
    except Exception:
        pass
    return None


def _download_file(url: str, dest: Path, expected_size: int | None = None) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if expected_size and dest.exists() and dest.stat().st_size == expected_size:
        print(f"[setup] Verified complete: {dest.name} ({expected_size / (1024*1024):.1f} MB)")
        return dest

    curl = _curl_bin()
    if curl:
        res = subprocess.run(
            [
                curl,
                "-4",
                "-fSL",
                "-C",
                "-",
                "--speed-time",
                "15",
                "--speed-limit",
                "10000",
                "--retry",
                "8",
                "--retry-all-errors",
                "-o",
                str(dest),
                url,
            ]
        )
        if res.returncode == 0:
            if expected_size and dest.stat().st_size != expected_size:
                raise RuntimeError(
                    f"Size mismatch for {dest.name}: got {dest.stat().st_size}, expected {expected_size}"
                )
            return dest

    # Pure-Python httpx resumable fallback (when curl is absent or fails)
    existing = dest.stat().st_size if dest.exists() else 0
    headers = {"Range": f"bytes={existing}-"} if existing > 0 else {}
    mode = "ab" if existing > 0 else "wb"
    with httpx.Client(timeout=None, follow_redirects=True) as client:
        with client.stream("GET", url, headers=headers) as resp:
            if resp.status_code == 416 and expected_size and existing == expected_size:
                return dest
            if resp.status_code == 200 and existing > 0:
                mode = "wb"
            resp.raise_for_status()
            with dest.open(mode) as fh:
                for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                    fh.write(chunk)

    if expected_size and dest.stat().st_size != expected_size:
        raise RuntimeError(
            f"Size mismatch for {dest.name}: got {dest.stat().st_size}, expected {expected_size}"
        )
    return dest


def _extract_archive(archive_path: Path, dest_dir: Path) -> None:
    name = archive_path.name.lower()
    if name.endswith(".zip"):
        with zipfile.ZipFile(archive_path) as zf:
            zf.extractall(dest_dir)
    elif name.endswith(".tar.gz") or name.endswith(".tgz"):
        with tarfile.open(archive_path, "r:gz") as tf:
            tf.extractall(dest_dir, filter="data")
    else:
        raise RuntimeError(f"Unsupported archive format: {archive_path.name}")


def install_llama_cpp(force: bool = False) -> Path:
    existing = find_llama_server()
    if existing and not force:
        print(f"[setup] llama-server already installed: {existing}")
        return existing

    # Respect system-installed llama-server on PATH when available (e.g. Homebrew on macOS / Linux pkg)
    if not force:
        sys_bin = shutil.which(_server_exe_name())
        if sys_bin:
            print(f"[setup] Found system llama-server on PATH: {sys_bin}")
            return Path(sys_bin)

    suffixes = _preferred_asset_suffixes()
    print(f"[setup] Querying recent ggml-org/llama.cpp releases for {sys.platform}/{platform.machine()} ({suffixes[0]})...")
    releases = _fetch_json("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=20")
    assert isinstance(releases, list)

    chosen = None
    tag = "unknown"
    for rel in releases:
        assets = rel.get("assets", [])
        for preferred in suffixes:
            for asset in assets:
                name = asset.get("name", "").lower()
                if name.endswith(preferred) and "cudart" not in name and "vulkan" not in name:
                    chosen = asset
                    tag = rel.get("tag_name", "unknown")
                    break
            if chosen:
                break
        if chosen:
            break

    if not chosen:
        sample = [(r.get("tag_name"), [a.get("name") for a in r.get("assets", [])[:3]]) for r in releases[:5]]
        raise RuntimeError(
            f"Could not find CPU archive matching {suffixes} in recent llama.cpp releases. Sample: {sample}"
        )

    url = chosen["browser_download_url"]
    size_bytes = chosen.get("size")
    size_mb = (size_bytes or 0) / (1024 * 1024)
    print(f"[setup] Downloading {chosen['name']} ({size_mb:.1f} MB) from {tag}...")

    BIN_DIR.mkdir(parents=True, exist_ok=True)
    archive_path = BIN_DIR / chosen["name"]
    _download_file(url, archive_path, expected_size=size_bytes)
    _extract_archive(archive_path, BIN_DIR)
    archive_path.unlink(missing_ok=True)

    server = find_llama_server()
    if not server:
        raise RuntimeError(f"{_server_exe_name()} not found after extracting into {BIN_DIR}")
    if sys.platform != "win32":
        server.chmod(server.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"[setup] Installed llama-server ({tag}): {server}")
    return server


def pick_gguf_pair(repo_id: str, prefer_quant: str = "q4_k_m-imat") -> tuple[str, str]:
    files = list_repo_files(repo_id)
    ggufs = [f for f in files if f.lower().endswith(".gguf")]
    mmproj = next((f for f in ggufs if "mmproj" in f.lower() and "q8" in f.lower()), None)
    if not mmproj:
        mmproj = next((f for f in ggufs if "mmproj" in f.lower()), None)

    model_candidates = [f for f in ggufs if "mmproj" not in f.lower()]
    model = next((f for f in model_candidates if prefer_quant.lower() in f.lower()), None)
    if not model:
        model = next((f for f in model_candidates if "q4_k_m" in f.lower()), None)
    if not model and model_candidates:
        model = model_candidates[0]

    if not model or not mmproj:
        raise RuntimeError(f"Could not resolve model + mmproj in {repo_id}. Found: {ggufs}")
    return model, mmproj


def download_hf_file(repo_id: str, filename: str, dest: Path) -> Path:
    url = f"https://huggingface.co/{repo_id}/resolve/main/{filename}"
    remote_size = _remote_content_length(url)
    print(f"[setup] Checking/downloading {repo_id}/{filename}...")
    return _download_file(url, dest, expected_size=remote_size)


def download_model_pair(repo_id: str, subdir: str, prefer_quant: str = "q4_k_m-imat") -> dict[str, str]:
    target_dir = MODELS_DIR / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    model_file, mmproj_file = pick_gguf_pair(repo_id, prefer_quant=prefer_quant)
    print(f"[setup] Resolved {repo_id}: {model_file} + {mmproj_file} -> {target_dir}")

    model_path = download_hf_file(repo_id, model_file, target_dir / model_file)
    mmproj_path = download_hf_file(repo_id, mmproj_file, target_dir / mmproj_file)
    return {
        "repo_id": repo_id,
        "model_file": model_file,
        "mmproj_file": mmproj_file,
        "model_path": str(model_path.resolve()),
        "mmproj_path": str(mmproj_path.resolve()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Setup cross-platform llama.cpp and QVAC VisionPsy2 GGUF models")
    parser.add_argument("--skip-490m", action="store_true", help="Only download VisionPsy2-850M")
    parser.add_argument("--quant", default="q4_k_m-imat", help="Preferred GGUF quant substring")
    parser.add_argument("--force-bin", action="store_true", help="Force re-download llama.cpp binary")
    args = parser.parse_args()

    server_path = install_llama_cpp(force=args.force_bin)
    info_850 = download_model_pair("qvac/VisionPsy2-850M-GGUF", "850m", prefer_quant=args.quant)
    manifest: dict[str, object] = {
        "platform": f"{sys.platform}-{platform.machine()}",
        "llama_server": str(server_path.resolve()),
        "visionpsy2_850m": info_850,
    }
    if not args.skip_490m:
        info_490 = download_model_pair("qvac/VisionPsy2-490M-GGUF", "490m", prefer_quant=args.quant)
        manifest["visionpsy2_490m"] = info_490

    manifest_path = MODELS_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[setup] Complete. Manifest written to {manifest_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[setup] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
