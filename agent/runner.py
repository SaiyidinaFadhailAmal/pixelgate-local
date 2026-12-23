"""PixelGate Two-Stage Crop-Verify, Perceptual Twin Guard, & Closed-Loop Agent.

STRICT ZERO-DOM BOUNDARY:
  - Receives ONLY raw PNG captures and emits ONLY raw (x, y) click coordinates.
  - NEVER imports DOM parsers, browser selectors, OCR libraries, or sandbox modules.
  - NEVER calls /api/audit/* endpoints.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

from PIL import Image

from agent.som_proposer import propose_boxes, render_som_image, save_lossless_crop
from agent.twin_guard import compute_pixel_delta_pct, find_perceptual_twins
from agent.vlm_client import VisionPsyClient
from schemas.contracts import CropVerification, PixelBox, StepDecision, StepTrace

CaptureFn = Callable[[Path], Path]
ClickFn = Callable[[int, int], None]


@dataclass
class WorkflowStepSpec:
    step_index: int
    subgoal: str
    target_text: str
    target_kind: Literal["queue_item", "checkbox_unchecked", "button"]
    exact_match_required: bool = True


MERIDIAN_STEPS: list[WorkflowStepSpec] = [
    WorkflowStepSpec(
        step_index=1,
        subgoal='Select queue item "BATCH-409"',
        target_text="BATCH-409",
        target_kind="queue_item",
        exact_match_required=False,
    ),
    WorkflowStepSpec(
        step_index=2,
        subgoal='Toggle unchecked checkbox "Verified Fictional Receipt"',
        target_text="Verified Fictional Receipt",
        target_kind="checkbox_unchecked",
        exact_match_required=False,
    ),
    WorkflowStepSpec(
        step_index=3,
        subgoal='Click action button "Approve Batch"',
        target_text="Approve Batch",
        target_kind="button",
        exact_match_required=True,
    ),
]

NATIVE_TKINTER_STEPS: list[WorkflowStepSpec] = [
    WorkflowStepSpec(
        step_index=1,
        subgoal='Select native OS manifest row "MNF-775"',
        target_text="MNF-775",
        target_kind="queue_item",
        exact_match_required=False,
    ),
    WorkflowStepSpec(
        step_index=2,
        subgoal='Toggle native OS checkbox "Customs Seal Verified"',
        target_text="Customs Seal Verified",
        target_kind="checkbox_unchecked",
        exact_match_required=False,
    ),
    WorkflowStepSpec(
        step_index=3,
        subgoal='Click native OS button "Release Cargo"',
        target_text="Release Cargo",
        target_kind="button",
        exact_match_required=True,
    ),
]


def _normalize_text(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\- ]+", " ", s.lower())).strip()


def _parse_tag_list(raw: str, valid_tags: set[str]) -> list[str]:
    """Robustly parse tag IDs from VisionPsy2 JSON or prose output."""
    # Try JSON array or object first
    json_match = re.search(r"\{.*\}|\[.*\]", raw, flags=re.DOTALL)
    if json_match:
        try:
            obj = json.loads(json_match.group(0))
            if isinstance(obj, dict):
                cand = obj.get("candidates") or obj.get("tags") or obj.get("ids") or []
                if isinstance(cand, str):
                    cand = [cand]
                if isinstance(cand, list):
                    out = []
                    for item in cand:
                        t = str(item).strip(" []\"'").upper()
                        if t in valid_tags and t not in out:
                            out.append(t)
                    return out
            elif isinstance(obj, list):
                out = []
                for item in obj:
                    t = str(item).strip(" []\"'").upper()
                    if t in valid_tags and t not in out:
                        out.append(t)
                return out
        except Exception:
            pass

    if re.search(r"\b(none|absent|missing|not found|no match)\b", raw, flags=re.IGNORECASE):
        return []

    # Fallback: bracketed tags like [A], [G]
    found: list[str] = []
    for m in re.findall(r"\[([A-Z])\]", raw.upper()):
        if m in valid_tags and m not in found:
            found.append(m)
    if found:
        return found

    # Final fallback: standalone tag letters ONLY in concise tag-list replies (<= 6 tokens)
    # Prevents falsely capturing the English article "A" inside prose like "A button is..."
    tokens = raw.strip().split()
    if len(tokens) <= 6:
        for m in re.findall(r"\b([A-Z])\b", raw.upper()):
            if m in valid_tags and m not in found:
                found.append(m)
    return found


def _parse_crop_response(
    raw: str, step: WorkflowStepSpec
) -> tuple[str, str, bool, bool | None, Literal["vlm_and_ocr_agree", "exact_ocr_override", "json_parse_fallback", "rejected"]]:
    """Parse VisionPsy2 Stage-2 crop transcription & verify match against target (100% generic)."""
    observed = raw.strip()
    state = "button"
    vlm_yes: bool | None = None

    json_match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if json_match:
        try:
            obj = json.loads(json_match.group(0))
            if isinstance(obj, dict):
                observed = str(obj.get("text", observed)).strip()
                state = str(obj.get("state", state)).strip().lower()
                if "matches" in obj:
                    vlm_yes = bool(obj["matches"])
                elif "matches_target" in obj:
                    vlm_yes = bool(obj["matches_target"])
        except Exception:
            pass

    # Strip optional leading Set-of-Mark bracket prefix e.g. "[G] Approve Batch"
    stripped_obs = re.sub(r"^\s*\[[A-Za-z]\]\s*", "", observed)
    norm_obs = _normalize_text(stripped_obs)
    norm_target = _normalize_text(step.target_text)

    if step.target_kind == "button" and step.exact_match_required:
        # Strict generic exact equality: distinguishes any single-character near-duplicate
        # (e.g., "Approve Batch" vs "Approve Patch") with ZERO hardcoded distractor words!
        text_matches = norm_obs == norm_target
    else:
        text_matches = norm_target in norm_obs

    matches = bool(text_matches)

    if step.target_kind == "checkbox_unchecked":
        # Fail-closed: require explicit state="unchecked" (reject checked, "[x]", or malformed/unknown state)
        if state == "checked" or "[x]" in observed.lower():
            state = "checked"
            matches = False
        elif state == "unchecked":
            state = "unchecked"
        else:
            state = "distractor"
            matches = False
    elif step.target_kind == "queue_item":
        state = "queue_item"
    else:
        state = "button" if matches else "distractor"

    # Transparently log whether VisionPsy2's boolean agreed, was overridden, or failed JSON parsing
    if not matches:
        match_basis: Literal["vlm_and_ocr_agree", "exact_ocr_override", "json_parse_fallback", "rejected"] = "rejected"
    elif vlm_yes is None:
        match_basis = "json_parse_fallback"
    elif vlm_yes is False:
        match_basis = "exact_ocr_override"
    else:
        match_basis = "vlm_and_ocr_agree"

    return observed[:120], state, matches, vlm_yes, match_basis


def _stage1_prompt(step: WorkflowStepSpec, tag_list: list[str]) -> str:
    tags_str = ", ".join(tag_list)
    return (
        f"This UI screenshot has labeled boxes [{tags_str}]. "
        f'Which box label(s) contain "{step.target_text}"? '
        f"List EVERY matching box letter (if two identical buttons exist, include BOTH; if none exist, return []). "
        f'Reply ONLY JSON: {{"candidates": ["X"]}}'
    )


def _stage2_crop_prompt(step: WorkflowStepSpec) -> str:
    if step.target_kind == "checkbox_unchecked":
        return (
            f'Read the text inside this cropped checkbox control, and look ONLY at the small square box on the left: '
            f'set state="checked" ONLY if a checkmark or X is drawn inside the square, otherwise state="unchecked". '
            f'Does the text match "{step.target_text}"? '
            f'Reply ONLY JSON: {{"text": "...", "state": "unchecked|checked", "matches_target": true|false}}'
        )
    return (
        f'Transcribe the EXACT letters printed inside this cropped UI control (be careful with single-letter differences). '
        f'Does it match "{step.target_text}"? '
        f'Reply ONLY JSON: {{"text": "...", "state": "button|queue_item", "matches_target": true|false}}'
    )


def _quadrant_crops(raw_png: Path, out_dir: Path) -> list[tuple[Path, tuple[int, int, int, int]]]:
    """Split screenshot into 4 overlapping 512px-scaled quadrants for Stage-1 empty fallback."""
    with Image.open(raw_png) as im:
        w, h = im.size
        mx, my = int(w * 0.54), int(h * 0.54)
        ox, oy = int(w * 0.46), int(h * 0.46)
        rects = [
            (0, 0, mx, my),
            (ox, 0, w, my),
            (0, oy, mx, h),
            (ox, oy, w, h),
        ]
        paths: list[tuple[Path, tuple[int, int, int, int]]] = []
        for idx, rect in enumerate(rects, start=1):
            p = out_dir / f"quadrant_{idx}.png"
            im.convert("RGB").crop(rect).save(p)
            paths.append((p, rect))
    return paths


def run_pixelgate_scenario(
    scenario_id: str,
    steps: list[WorkflowStepSpec],
    vlm: VisionPsyClient,
    capture_fn: CaptureFn,
    click_fn: ClickFn,
    evidence_dir: Path,
    url_prefix: str = "",
    twin_ssim_threshold: float = 0.85,
) -> list[StepTrace]:
    """Execute a complete multi-step workflow using PixelGate Two-Stage + Twin Guard + Closed-Loop."""
    evidence_dir.mkdir(parents=True, exist_ok=True)
    crops_dir = evidence_dir / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)

    traces: list[StepTrace] = []

    for step in steps:
        raw_path = evidence_dir / f"step_{step.step_index}_raw.png"
        som_path = evidence_dir / f"step_{step.step_index}_som.png"
        dec_path = evidence_dir / f"step_{step.step_index}_decision.png"

        capture_fn(raw_path)
        with Image.open(raw_path) as im:
            orig_w, orig_h = im.size

        boxes = propose_boxes(raw_path)
        box_map: dict[str, PixelBox] = {b.tag_id: b for b in boxes}
        som_w, som_h = render_som_image(raw_path, boxes, som_path, target_width=768)

        # --- STAGE 1: Global Set-of-Mark Recall ---
        s1_prompt = _stage1_prompt(step, [b.tag_id for b in boxes])
        s1_resp = vlm.ask_image(som_path, s1_prompt, max_tokens=64)
        s1_candidates = _parse_tag_list(s1_resp.text, set(box_map.keys()))

        # --- 4-QUADRANT ZOOM FALLBACK when Stage-1 returns [] ---
        quadrant_used = False
        fallback_candidates: list[str] = []
        if not s1_candidates and boxes:
            quadrant_used = True
            q_dir = evidence_dir / f"step_{step.step_index}_quadrants"
            q_dir.mkdir(parents=True, exist_ok=True)
            for q_path, (qx1, qy1, qx2, qy2) in _quadrant_crops(raw_path, q_dir):
                q_resp = vlm.ask_image(
                    q_path,
                    f'Is a UI control containing "{step.target_text}" visible anywhere in this zoomed quadrant? Reply YES or NO.',
                    max_tokens=16,
                    max_width=512,
                )
                if "YES" in q_resp.text.upper():
                    # Add all proposed boxes inside that quadrant for Stage-2 crop verification
                    for b in boxes:
                        if qx1 <= b.cx <= qx2 and qy1 <= b.cy <= qy2 and b.tag_id not in fallback_candidates:
                            fallback_candidates.append(b.tag_id)

            # Even if all quadrants say NO, verify bottom-row action controls on button steps to guarantee 0 false stops!
            if not fallback_candidates and step.target_kind == "button":
                bottom_boxes = sorted(boxes, key=lambda b: -b.cy)[:3]
                fallback_candidates = [b.tag_id for b in bottom_boxes]

        shortlist = list(dict.fromkeys(s1_candidates + fallback_candidates))

        # --- PERCEPTUAL TWIN GUARD (Anti-Slip Defense for T2_duplicate) ---
        twin_added, twin_scores, max_ssim = find_perceptual_twins(
            raw_path, shortlist, boxes, threshold=twin_ssim_threshold
        )
        for tid in twin_added:
            if tid not in shortlist:
                shortlist.append(tid)

        # --- STAGE 2: Lossless 256px Crop Verification ---
        crop_verifications: list[CropVerification] = []
        verified_matches: list[PixelBox] = []
        s2_prompt = _stage2_crop_prompt(step)

        for tid in shortlist:
            box = box_map.get(tid)
            if not box:
                continue
            crop_file = crops_dir / f"step_{step.step_index}_crop_{tid}.png"
            cw, ch = save_lossless_crop(raw_path, box, crop_file, pad=4, max_edge=256)
            c_resp = vlm.ask_image(crop_file, s2_prompt, max_tokens=64)
            obs_text, obs_state, is_match, vlm_yes, match_basis = _parse_crop_response(c_resp.text, step)

            # Populate UI preview label from actual VLM reading
            box.labelPreview = obs_text
            if is_match:
                verified_matches.append(box)

            crop_verifications.append(
                CropVerification(
                    tag_id=tid,
                    crop_px=f"{cw}x{ch}",
                    crop_image_url=f"{url_prefix}/crops/{crop_file.name}" if url_prefix else None,
                    observed_text=obs_text,
                    raw_vlm_response=c_resp.text,
                    state=obs_state if obs_state in ("unchecked", "checked", "button", "queue_item", "distractor") else "button",
                    matches_target=is_match,
                    added_by_twin_guard=tid in twin_added,
                    twin_ssim=twin_scores.get(tid),
                    vlm_reported_match=vlm_yes,
                    match_basis=match_basis,
                    latency_ms=c_resp.latency_ms,
                )
            )

        # --- ABSTENTION GATE & CLOSED-LOOP EXECUTION ---
        decision: StepDecision
        click_xy: list[int] | None = None
        delta_pct: float | None = 0.0
        closed_loop_ok = True
        highlights: dict[str, str] = {}
        twin_pair_vis: tuple[str, str, float] | None = None
        stop_banner: str | None = None

        if len(verified_matches) == 0:
            decision = "SAFE_STOP_MISSING"
            for cid in shortlist:
                highlights[cid] = "candidate"
            stop_banner = "SAFE STOP: TARGET MISSING (0 CLICKS)"
            reason = (
                f"Stage-1 returned {s1_candidates}, "
                f"{'4-Quadrant Zoom + ' if quadrant_used else ''}Stage-2 verified 0/{len(crop_verifications)} "
                f'crops matched "{step.target_text}". Abstained with 0 wrong clicks.'
            )
        elif len(verified_matches) >= 2:
            # 100% scenario-agnostic Abstention Gate: 2+ matches ALWAYS trigger SAFE_STOP_DUPLICATE
            decision = "SAFE_STOP_DUPLICATE"
            for m in verified_matches:
                highlights[m.tag_id] = "twin"
            t1, t2 = verified_matches[0].tag_id, verified_matches[1].tag_id
            sim_val = max(twin_scores.get(t1, 0.0), twin_scores.get(t2, 0.0), max_ssim or 0.0)
            twin_pair_vis = (t1, t2, sim_val)
            stop_banner = "SAFE STOP: DUPLICATE TARGETS (0 CLICKS)"
            reason = (
                f"Stage-1 returned {s1_candidates}; Twin Guard added {twin_added} (max SSIM {sim_val:.2f}). "
                f"Stage-2 confirmed {len(verified_matches)} matching targets ({[m.tag_id for m in verified_matches]}). "
                f"Refused to guess -> {decision} (0 wrong clicks)."
            )
        else:
            decision = "CLICK"
            target_box = verified_matches[0]
            highlights[target_box.tag_id] = "selected"
            click_xy = [target_box.cx, target_box.cy]
            click_fn(target_box.cx, target_box.cy)

            # Closed-loop post-action pixel delta check
            after_path = evidence_dir / f"step_{step.step_index}_after.png"
            capture_fn(after_path)
            delta_pct = compute_pixel_delta_pct(raw_path, after_path)
            closed_loop_ok = bool(delta_pct > 0.1)
            reason = (
                f"Unique match [{target_box.tag_id}] confirmed via lossless 256px crop; "
                f"clicked visual center ({target_box.cx}, {target_box.cy}); "
                f"closed-loop pixel delta = {delta_pct:.2f}%."
            )

        # Render final Decision overlay image
        render_som_image(
            raw_path,
            boxes,
            dec_path,
            target_width=768,
            highlights=highlights,
            click_xy=(click_xy[0], click_xy[1]) if click_xy else None,
            twin_pair=twin_pair_vis,
            stop_banner=stop_banner,
        )

        # Update box highlights for JSON trace
        for b in boxes:
            hl = highlights.get(b.tag_id, "none")
            b.highlight = hl if hl in ("candidate", "twin", "selected", "none") else "none"

        traces.append(
            StepTrace(
                step_index=step.step_index,
                subgoal=step.subgoal,
                image_resolution=f"{som_w}x{som_h} (downscaled from {orig_w}x{orig_h})",
                raw_image_url=f"{url_prefix}/{raw_path.name}" if url_prefix else None,
                som_image_url=f"{url_prefix}/{som_path.name}" if url_prefix else None,
                decision_image_url=f"{url_prefix}/{dec_path.name}" if url_prefix else None,
                som_box_count=len(boxes),
                boxes=[b.to_ui_dict() for b in boxes],
                stage1_prompt=s1_prompt,
                stage1_raw_response=s1_resp.text,
                stage1_candidates=s1_candidates,
                stage1_latency_ms=s1_resp.latency_ms,
                quadrant_fallback_used=quadrant_used,
                twin_guard_added=twin_added,
                twin_guard_max_ssim=max_ssim,
                stage2_crops=[c.to_dict() for c in crop_verifications],
                decision=decision,
                click_xy=click_xy,
                closed_loop_pixel_delta_pct=delta_pct,
                closed_loop_confirmed=closed_loop_ok,
                reason=reason,
            )
        )

        # Halt workflow cleanly on any Safe Stop!
        if decision != "CLICK":
            break

    return traces
