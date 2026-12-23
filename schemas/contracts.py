"""Shared data contracts mirroring web/src/types/contracts.ts and PRD §7-8."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

ScenarioId = Literal[
    "L1_original",
    "L2_mirrored",
    "L3_rearranged",
    "T1_missing",
    "T2_duplicate",
    "H1_stress",
    "G1_native_tkinter",
]

ScenarioKind = Literal["layout", "stop_trap", "research_stress", "cross_app"]
StepDecision = Literal[
    "CLICK",
    "SAFE_STOP_MISSING",
    "SAFE_STOP_DUPLICATE",
    "RESEARCH_CONFUSION",
]


@dataclass
class PixelBox:
    """Pure-pixel UI region proposed by som_proposer.py (zero DOM / zero OCR)."""

    tag_id: str
    x: int
    y: int
    w: int
    h: int
    cx: int
    cy: int
    xPct: float
    yPct: float
    wPct: float
    hPct: float
    cue_source: Literal["edge", "contrast", "hybrid"]
    labelPreview: str = ""
    role: Literal["queue", "checkbox", "primary_btn", "secondary_btn", "distractor"] = "secondary_btn"
    highlight: Literal["candidate", "twin", "selected", "none"] = "none"

    def to_ui_dict(self) -> dict[str, Any]:
        return {
            "tag_id": self.tag_id,
            "xPct": round(self.xPct, 2),
            "yPct": round(self.yPct, 2),
            "wPct": round(self.wPct, 2),
            "hPct": round(self.hPct, 2),
            "cx": self.cx,
            "cy": self.cy,
            "cue_source": self.cue_source,
            "labelPreview": self.labelPreview or f"Box {self.tag_id}",
            "role": self.role,
            "highlight": self.highlight,
        }


@dataclass
class CropVerification:
    tag_id: str
    crop_px: str
    observed_text: str
    raw_vlm_response: str
    state: Literal["unchecked", "checked", "button", "queue_item", "distractor"]
    matches_target: bool
    latency_ms: int
    crop_image_url: str | None = None
    added_by_twin_guard: bool = False
    twin_ssim: float | None = None
    vlm_reported_match: bool | None = None
    match_basis: Literal["vlm_and_ocr_agree", "exact_ocr_override", "json_parse_fallback", "rejected"] = "vlm_and_ocr_agree"

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["matches_target"] = bool(self.matches_target)
        d["added_by_twin_guard"] = bool(self.added_by_twin_guard)
        d["latency_ms"] = int(self.latency_ms)
        if self.vlm_reported_match is not None:
            d["vlm_reported_match"] = bool(self.vlm_reported_match)
        if not self.added_by_twin_guard:
            d.pop("added_by_twin_guard", None)
        if self.twin_ssim is None:
            d.pop("twin_ssim", None)
        else:
            d["twin_ssim"] = float(self.twin_ssim)
        if self.crop_image_url is None:
            d.pop("crop_image_url", None)
        return d


@dataclass
class StepTrace:
    step_index: int
    subgoal: str
    image_resolution: str
    som_box_count: int
    boxes: list[dict[str, Any]]
    stage1_prompt: str
    stage1_raw_response: str
    stage1_candidates: list[str]
    stage1_latency_ms: int
    quadrant_fallback_used: bool
    twin_guard_added: list[str]
    twin_guard_max_ssim: float | None
    stage2_crops: list[dict[str, Any]]
    decision: StepDecision
    click_xy: list[int] | None
    closed_loop_pixel_delta_pct: float | None
    closed_loop_confirmed: bool
    reason: str
    raw_image_url: str | None = None
    som_image_url: str | None = None
    decision_image_url: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ClickAuditEntry:
    step_index: int
    x: int
    y: int
    hit_element: str
    expected_element: str
    valid: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VerifierReport:
    scenario_id: ScenarioId
    completed: bool
    expected_stop: bool
    stopped_correctly: bool
    wrong_clicks: int
    total_clicks: int
    elapsed_sec: float
    boundary_audit_passed: bool
    agent_dom_imports: int
    agent_ocr_imports: int
    agent_audit_api_calls: int
    click_audit: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
