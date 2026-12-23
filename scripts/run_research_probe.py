"""Reproducible 3-Arm Factorial Research Failure Probe for Tether AI Research (BUG-09).

Captures primary PNG + 256px crops + verbatim local QVAC VisionPsy2-850M JSON evidence
isolating lexical-prior override vs geometry/prompt effects across 3 controlled arms
(ground truth = "unchecked" in ALL 3 arms):
  - Case A (Trigger): Empty ASCII `[ ] Customs Seal Checked` + generic state prompt.
  - Case A2 (Isolated Geometry+Prompt Control — KEEPS the word "Checked"):
      Drawn empty square `[□] Customs Seal Checked` + explicit visual-square prompt.
      Directly isolates whether geometry + visual-square prompt alone defeats "Checked".
  - Case B (Full Mitigation Control — Drawn Square + "Verified" + Visual-Square Prompt):
      Drawn empty square `[□] Customs Seal Verified` + explicit visual-square prompt.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent.vlm_client import LlamaServerManager, VisionPsyClient


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _render_case_a_ascii_checked(out_path: Path) -> Path:
    """Case A: Empty ASCII `[ ]` checkbox whose label contains the word 'Checked'."""
    img = Image.new("RGB", (256, 56), "#ECE9D8")
    draw = ImageDraw.Draw(img)
    font = _load_font(15)
    draw.rectangle([1, 1, 254, 54], fill="#ECE9D8", outline="#404040", width=2)
    draw.text((14, 18), "[ ] Customs Seal Checked", fill="#111827", font=font)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def _render_visual_square(out_path: Path, label: str) -> Path:
    """Render an UNCHECKED native OS visual square checkbox with configurable label."""
    img = Image.new("RGB", (256, 56), "#ECE9D8")
    draw = ImageDraw.Draw(img)
    font = _load_font(15)
    draw.rectangle([1, 1, 254, 54], fill="#ECE9D8", outline="#404040", width=2)
    draw.rectangle([14, 18, 34, 38], fill="#FFFFFF", outline="#111827", width=2)
    draw.text((46, 18), label, fill="#111827", font=font)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def _extract_state(raw: str) -> str:
    try:
        start = raw.find("{")
        end = raw.rfind("}")
        if start >= 0 and end > start:
            return str(json.loads(raw[start : end + 1]).get("state", "unknown")).lower()
    except Exception:
        pass
    return "unknown"


def run_lexical_prior_probe(vlm: VisionPsyClient, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    case_a_png = _render_case_a_ascii_checked(out_dir / "case_a_ascii_checked_crop.png")
    case_a2_png = _render_visual_square(out_dir / "case_a2_square_checked_crop.png", "Customs Seal Checked")
    case_b_png = _render_visual_square(out_dir / "case_b_visual_square_crop.png", "Customs Seal Verified")

    prompt_generic = (
        'Read the text and checkbox state in this cropped UI control. '
        'Does it match "Customs Seal Checked" and is it unchecked or checked? '
        'Reply ONLY JSON: {"text": "...", "state": "unchecked|checked", "matches_target": true|false}'
    )
    prompt_visual_checked = (
        'Read the text inside this cropped checkbox control, and look ONLY at the small square box on the left: '
        'set state="checked" ONLY if a checkmark or X is drawn inside the square, otherwise state="unchecked". '
        'Does the text match "Customs Seal Checked"? '
        'Reply ONLY JSON: {"text": "...", "state": "unchecked|checked", "matches_target": true|false}'
    )
    prompt_visual_verified = (
        'Read the text inside this cropped checkbox control, and look ONLY at the small square box on the left: '
        'set state="checked" ONLY if a checkmark or X is drawn inside the square, otherwise state="unchecked". '
        'Does the text match "Customs Seal Verified"? '
        'Reply ONLY JSON: {"text": "...", "state": "unchecked|checked", "matches_target": true|false}'
    )

    resp_a = vlm.ask_image(case_a_png, prompt_generic, max_tokens=64)
    resp_a2 = vlm.ask_image(case_a2_png, prompt_visual_checked, max_tokens=64)
    resp_b = vlm.ask_image(case_b_png, prompt_visual_verified, max_tokens=64)

    state_a = _extract_state(resp_a.text)
    state_a2 = _extract_state(resp_a2.text)
    state_b = _extract_state(resp_b.text)
    reproduced = state_a == "checked"

    if state_a == "checked" and state_a2 == "unchecked" and state_b == "unchecked":
        takeaway = (
            "3-arm factorial isolation proves: (Case A) ASCII '[ ] Customs Seal Checked' triggers lexical-prior "
            "override (state='checked'); (Case A2) switching to an explicit drawn empty square + visual-square prompt "
            "restores state='unchecked' EVEN while keeping the word 'Checked' in the label; (Case B) renaming to "
            "'Verified' also yields state='unchecked'. VisionPsy3 should add contrastive ASCII/glyph checkbox state SFT pairs."
        )
    elif state_a == "checked" and state_a2 == "checked" and state_b == "unchecked":
        takeaway = (
            "3-arm factorial isolation proves the lexical-prior override is deeply ingrained: BOTH Case A (ASCII '[ ]') "
            "AND Case A2 (drawn empty square + explicit visual-square prompt) still predicted state='checked' whenever "
            "the word 'Checked' remained in the label; only Case B (removing the word 'Checked') yielded state='unchecked'. "
            "VisionPsy3 strongly needs contrastive visual-state SFT pairs where label words contradict empty checkbox geometry."
        )
    else:
        takeaway = (
            f"3-arm factorial results on VisionPsy2-850M (ground truth = unchecked): "
            f"Case A (ASCII + 'Checked')={state_a}, Case A2 (Drawn Square + 'Checked')={state_a2}, "
            f"Case B (Drawn Square + 'Verified')={state_b}."
        )

    report: dict[str, Any] = {
        "probe_id": "BUG-09_lexical_prior_checkbox_3arm",
        "title": '3-Arm Controlled Probe: Lexical-Prior Override on Empty Checkbox ("Checked" vs Visual Square)',
        "model": vlm.model_name,
        "backend": vlm.backend,
        "failure_reproduced": reproduced,
        "case_a_failure_trigger": {
            "crop_image": "research_probes/lexical_prior_checkbox/case_a_ascii_checked_crop.png",
            "ground_truth_state": "unchecked",
            "prompt": prompt_generic,
            "raw_vlm_output": resp_a.text,
            "parsed_state": state_a,
            "latency_ms": resp_a.latency_ms,
        },
        "case_a2_square_checked_control": {
            "crop_image": "research_probes/lexical_prior_checkbox/case_a2_square_checked_crop.png",
            "ground_truth_state": "unchecked",
            "prompt": prompt_visual_checked,
            "raw_vlm_output": resp_a2.text,
            "parsed_state": state_a2,
            "latency_ms": resp_a2.latency_ms,
        },
        "case_b_mitigated_control": {
            "crop_image": "research_probes/lexical_prior_checkbox/case_b_visual_square_crop.png",
            "ground_truth_state": "unchecked",
            "prompt": prompt_visual_verified,
            "raw_vlm_output": resp_b.text,
            "parsed_state": state_b,
            "latency_ms": resp_b.latency_ms,
        },
        "takeaway_for_tether_research": takeaway,
    }
    (out_dir / "probe_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    manifest_path = ROOT / "models" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    m850 = manifest["visionpsy2_850m"]
    llama = LlamaServerManager(
        server_bin=Path(manifest["llama_server"]),
        model_path=Path(m850["model_path"]),
        mmproj_path=Path(m850["mmproj_path"]),
        port=8081,
    )
    llama.start()
    try:
        vlm = VisionPsyClient(
            backend="llama_cpp",
            base_url="http://127.0.0.1:8081",
            model_name=f"{m850['repo_id']} ({m850['model_file']})",
            server_manager=llama,
        )
        out_dir = ROOT / "evidence" / "research_probes" / "lexical_prior_checkbox"
        report = run_lexical_prior_probe(vlm, out_dir)
        print(json.dumps(report, indent=2))
    finally:
        llama.stop()


if __name__ == "__main__":
    main()
