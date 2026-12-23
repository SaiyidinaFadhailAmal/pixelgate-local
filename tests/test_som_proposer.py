"""Pure-pixel SoM proposer & Perceptual Twin Guard unit tests (web-like & native tkinter)."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from agent.som_proposer import propose_boxes
from agent.twin_guard import compute_pixel_delta_pct, find_perceptual_twins
from sandbox_native.app import NativeHarborManifestApp


def _draw_duplicate_button_screen(path: Path) -> None:
    img = Image.new("RGB", (1280, 720), "#F6F1E7")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    # Top banner
    draw.rectangle([0, 0, 1280, 30], fill="#FBE7BF")
    # Two visually identical green buttons at totally different screen coordinates!
    for x1, y1 in ((900, 140), (900, 560)):
        draw.rectangle([x1, y1, x1 + 210, y1 + 52], fill="#2F6B45", outline="#235235", width=3)
        draw.text((x1 + 48, y1 + 20), "Approve Batch", fill="#FFFFFF", font=font)
    # One distinct red button
    draw.rectangle([420, 560, 610, 612], fill="#F9E6E4", outline="#A3241A", width=3)
    draw.text((465, 580), "Reject Batch", fill="#7A1B13", font=font)
    img.save(path)


def test_proposer_and_twin_guard_detect_identical_duplicate_buttons(tmp_path: Path) -> None:
    img_path = tmp_path / "dup.png"
    _draw_duplicate_button_screen(img_path)

    boxes = propose_boxes(img_path)
    assert len(boxes) >= 3, f"Expected >= 3 UI boxes, got {len(boxes)}"

    # Pick the bottom-right Approve button by coordinates, simulate Stage-1 ONLY recalling that one
    bottom_approve = min(boxes, key=lambda b: abs(b.cx - 1005) + abs(b.cy - 586))
    top_approve = min(boxes, key=lambda b: abs(b.cx - 1005) + abs(b.cy - 166))
    assert bottom_approve.tag_id != top_approve.tag_id

    added, scores, max_ssim = find_perceptual_twins(
        img_path, [bottom_approve.tag_id], boxes, threshold=0.85
    )
    assert top_approve.tag_id in added, f"Twin guard failed to catch identical button! scores={scores}"
    assert (max_ssim or 0.0) >= 0.90


def test_proposer_detects_native_tkinter_widgets_unmodified(tmp_path: Path) -> None:
    app = NativeHarborManifestApp(audit_path=tmp_path / "audit.json", headless_render=True)
    png_path = tmp_path / "native.png"
    app.capture_png(png_path)

    boxes = propose_boxes(png_path)
    # Must recall all 6 classic Win32 tkinter controls without changing a single parameter!
    for role, (x1, y1, x2, y2) in app.hitboxes.items():
        tx, ty = (x1 + x2) // 2, (y1 + y2) // 2
        hit = any(b.x <= tx <= b.x + b.w and b.y <= ty <= b.y + b.h for b in boxes)
        assert hit, f"Pure-pixel proposer missed native tkinter widget {role} at ({tx}, {ty})"

    # Also verify closed-loop pixel delta detects state transition across ALL 3 steps (including Step 3 RELEASED!)
    app.click_xy(190, 248)
    after_1 = tmp_path / "native_after_1.png"
    app.capture_png(after_1)
    assert compute_pixel_delta_pct(png_path, after_1) > 0.5

    app.click_xy(520, 277)
    after_2 = tmp_path / "native_after_2.png"
    app.capture_png(after_2)
    assert compute_pixel_delta_pct(after_1, after_2) > 0.5

    app.click_xy(785, 439)
    after_3 = tmp_path / "native_after_3.png"
    app.capture_png(after_3)
    assert compute_pixel_delta_pct(after_2, after_3) > 0.5
    assert app.released is True


def test_proposer_and_vlm_dual_backend_contract() -> None:
    from agent.runner import MERIDIAN_STEPS, _parse_crop_response, _parse_tag_list
    from agent.vlm_client import LlamaServerManager, VisionPsyClient

    c_llama = VisionPsyClient(backend="llama_cpp")
    c_tf = VisionPsyClient(backend="transformers")
    assert c_llama.backend == "llama_cpp"
    assert c_tf.backend == "transformers"

    # Verify _parse_tag_list handles scalar string candidates and blocks English article "A" in prose
    valid = {"A", "B", "C", "H"}
    assert _parse_tag_list('{"candidates": "B"}', valid) == ["B"]
    assert _parse_tag_list("A matching target button is nowhere on this screen", valid) == []
    assert _parse_tag_list("B, H", valid) == ["B", "H"]

    # Verify malformed JSON logs match_basis="json_parse_fallback" (never "vlm_and_ocr_agree")
    obs, state, matched, vlm_yes, basis = _parse_crop_response(
        '{"text": "BATCH-409", "matches_target": true"}', MERIDIAN_STEPS[0]
    )
    assert matched is True
    assert vlm_yes is None
    assert basis == "json_parse_fallback"

    # Verify malformed/unknown checkbox state fails closed (matches=False)
    _, cb_state, cb_matched, _, cb_basis = _parse_crop_response(
        "malformed non-json checkbox Verified Fictional Receipt", MERIDIAN_STEPS[1]
    )
    assert cb_matched is False
    assert cb_state == "distractor"
    assert cb_basis == "rejected"

    # Verify LlamaServerManager never writes logs into system-installed server_bin.parent
    fake_sys_bin = Path("/usr/bin/llama-server")
    mgr = LlamaServerManager(fake_sys_bin, Path("m.gguf"), Path("mm.gguf"), port=8089)
    assert mgr._log_path.parent != fake_sys_bin.parent
