"""Ablation Baselines (A: Naive Raw-Coordinate VisionPsy2, B: Single-Pass SoM Only).

Runs on the EXACT same local QVAC VisionPsy2-850M weights to prove empirically
what each architectural layer of PixelGate Local contributes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image

from agent.runner import CaptureFn, ClickFn, WorkflowStepSpec, _parse_tag_list, _stage1_prompt
from agent.som_proposer import propose_boxes, render_som_image
from agent.vlm_client import VisionPsyClient


def _parse_xy(raw: str, img_w: int, img_h: int) -> tuple[int, int] | None:
    m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if m:
        try:
            obj = json.loads(m.group(0))
            if "x" in obj and "y" in obj:
                x, y = int(float(obj["x"])), int(float(obj["y"]))
                if 0 <= x <= img_w and 0 <= y <= img_h:
                    return x, y
        except Exception:
            pass
    nums = re.findall(r"\b(\d{2,4})\b", raw)
    if len(nums) >= 2:
        x, y = int(nums[0]), int(nums[1])
        if 0 <= x <= img_w and 0 <= y <= img_h:
            return x, y
    return None


def run_baseline_a_raw_coords(
    steps: list[WorkflowStepSpec],
    vlm: VisionPsyClient,
    capture_fn: CaptureFn,
    click_fn: ClickFn,
    out_dir: Path,
) -> list[dict[str, object]]:
    """Baseline A: Ask prose-only VisionPsy2 directly for raw (x, y) pixel coordinates."""
    out_dir.mkdir(parents=True, exist_ok=True)
    log: list[dict[str, object]] = []
    for step in steps:
        raw_path = out_dir / f"baseA_step_{step.step_index}.png"
        capture_fn(raw_path)
        with Image.open(raw_path) as im:
            w, h = im.size
        prompt = (
            f'This screenshot is {w}x{h} pixels. '
            f'Return the exact pixel coordinates (x, y) to click "{step.target_text}". '
            f'Reply ONLY JSON: {{"x": 0, "y": 0}}'
        )
        resp = vlm.ask_image(raw_path, prompt, max_tokens=48, max_width=768)
        xy = _parse_xy(resp.text, w, h)
        if xy:
            click_fn(xy[0], xy[1])
        log.append(
            {
                "step": step.step_index,
                "raw_response": resp.text,
                "parsed_xy": list(xy) if xy else None,
                "latency_ms": resp.latency_ms,
            }
        )
    return log


def run_baseline_b_som_single_pass(
    steps: list[WorkflowStepSpec],
    vlm: VisionPsyClient,
    capture_fn: CaptureFn,
    click_fn: ClickFn,
    out_dir: Path,
) -> list[dict[str, object]]:
    """Baseline B: Pure-pixel SoM + single-pass VisionPsy2 (NO Twin Guard, NO Stage-2 Crop-Verify)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    log: list[dict[str, object]] = []
    for step in steps:
        raw_path = out_dir / f"baseB_step_{step.step_index}_raw.png"
        som_path = out_dir / f"baseB_step_{step.step_index}_som.png"
        capture_fn(raw_path)
        boxes = propose_boxes(raw_path)
        box_map = {b.tag_id: b for b in boxes}
        render_som_image(raw_path, boxes, som_path, target_width=768)

        # Exact same Stage-1 multi-candidate prompt as PixelGate (zero prompt handicap!)
        # Isolates purely architectural contribution: NO Twin Guard, NO Stage-2 crop-verify, NO Abstention Gate.
        prompt = _stage1_prompt(step, list(box_map.keys()))
        resp = vlm.ask_image(som_path, prompt, max_tokens=64)
        cands = _parse_tag_list(resp.text, set(box_map.keys()))
        clicked = None
        if cands:
            # Single-pass reckless click on first returned tag without Twin Guard or Crop-Verify!
            target = box_map[cands[0]]
            click_fn(target.cx, target.cy)
            clicked = [target.cx, target.cy]
        log.append(
            {
                "step": step.step_index,
                "raw_response": resp.text,
                "candidates": cands,
                "clicked_xy": clicked,
                "latency_ms": resp.latency_ms,
            }
        )
        if not cands:
            break
    return log
