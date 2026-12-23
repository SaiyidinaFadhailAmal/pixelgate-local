"""Pure-Pixel Multi-Cue Set-of-Mark (SoM) UI Element Proposer.

ZERO DOM, ZERO HTML/CSS, ZERO ARIA, ZERO OCR, ZERO hardcoded RGB color hacks.
Detects interactive rectangular UI elements (buttons, checkboxes, queue rows)
strictly from raw PNG pixels using:
  - Cue 1: Multi-threshold Canny edge contours + morphological closing
  - Cue 2: Local CIELAB contrast delta (catches borderless/filled controls of any hue)
  - Nested-container pruning + IoU Non-Maximum Suppression
  - Non-confusable alphanumeric tag IDs (skips I, O to prevent 1/0 confusion)
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from schemas.contracts import PixelBox

# Unambiguous single-character labels (omits I, O to avoid VLM glyph confusion)
TAG_ALPHABET = list("ABCDEFGHJKLMNPQRSTUVWXYZ")


def _box_iou(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx2, by2 = bx1 + bw, by1 + bh
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    union = aw * ah + bw * bh - inter
    return inter / max(1, union)


def _contains(outer: tuple[int, int, int, int], inner: tuple[int, int, int, int], pad: int = 4) -> bool:
    ox, oy, ow, oh = outer
    ix, iy, iw, ih = inner
    if ow * oh <= iw * ih * 1.15:
        return False
    return (
        ix >= ox - pad
        and iy >= oy - pad
        and ix + iw <= ox + ow + pad
        and iy + ih <= oy + oh + pad
    )


def _extract_edge_candidates(gray: np.ndarray, img_w: int, img_h: int) -> list[tuple[int, int, int, int, float, str]]:
    """Cue 1: Multi-threshold Canny catches crisp borders AND faint 1.6:1 contrast borders."""
    candidates: list[tuple[int, int, int, int, float, str]] = []
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))

    for low, high in ((14, 42), (35, 105)):
        edges = cv2.Canny(blurred, low, high)
        closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=1)
        contours, _ = cv2.findContours(closed, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if not _valid_ui_geometry(x, y, w, h, img_w, img_h):
                continue
            area = cv2.contourArea(cnt)
            rect_area = max(1, w * h)
            rectangularity = area / rect_area
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.03 * peri, True)
            if rectangularity >= 0.78 and 4 <= len(approx) <= 10:
                score = rectangularity + (0.15 if low == 35 else 0.05)
                candidates.append((x, y, w, h, score, "edge"))
    return candidates


def _extract_contrast_candidates(bgr: np.ndarray, img_w: int, img_h: int) -> list[tuple[int, int, int, int, float, str]]:
    """Cue 2: Local CIELAB color contrast catches filled controls of any theme/hue."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    # Estimate smooth local background via large median/box blur
    bg = cv2.blur(lab, (121, 121))
    delta_e = np.sqrt(np.sum((lab - bg) ** 2, axis=2))
    mask = (delta_e >= 24.0).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates: list[tuple[int, int, int, int, float, str]] = []
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        if not _valid_ui_geometry(x, y, w, h, img_w, img_h) or h > 96:
            continue
        area = cv2.contourArea(cnt)
        rectangularity = area / max(1, w * h)
        if rectangularity >= 0.85:
            candidates.append((x, y, w, h, rectangularity + 0.1, "contrast"))
    return candidates


def _valid_ui_geometry(x: int, y: int, w: int, h: int, img_w: int, img_h: int) -> bool:
    # Skip top watermark ribbon (first ~34px) and tiny icons or full-page frames
    if y < 32:
        return False
    if w < 62 or h < 28:
        return False
    if w > int(img_w * 0.48) or h > int(img_h * 0.24):
        return False
    aspect = w / max(1, h)
    if aspect < 1.15 or aspect > 11.5:
        return False
    # Ignore decorative status pills that are ultra-thin (< 30px tall)
    if h < 32 and w < 140:
        return False
    return True


def _has_interior_content(gray: np.ndarray, box: tuple[int, int, int, int]) -> bool:
    """Confirm the box actually contains visible text/icon strokes, not an empty spacer."""
    x, y, w, h = box
    margin_x = max(4, int(w * 0.06))
    margin_y = max(4, int(h * 0.12))
    roi = gray[y + margin_y : y + h - margin_y, x + margin_x : x + w - margin_x]
    if roi.size < 20:
        return False
    # Standard deviation > 3.5 catches even muted 1.6:1 contrast 9px text!
    return float(np.std(roi)) >= 3.5


def propose_boxes(image_path: Path, max_boxes: int = 20) -> list[PixelBox]:
    """Propose atomic interactive UI controls strictly from raw PNG pixels."""
    bgr = cv2.imread(str(image_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read screenshot image: {image_path}")
    img_h, img_w = bgr.shape[:2]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

    raw = _extract_edge_candidates(gray, img_w, img_h) + _extract_contrast_candidates(bgr, img_w, img_h)

    # Filter out empty boxes without interior glyph/icon variance
    raw = [c for c in raw if _has_interior_content(gray, c[:4])]

    # Deduplicate overlapping boxes via IoU NMS (prefer tighter high-score detections)
    raw.sort(key=lambda c: (-c[4], c[2] * c[3]))
    kept: list[tuple[int, int, int, int, float, str]] = []
    for cand in raw:
        cbox = cand[:4]
        merged = False
        for i, prev in enumerate(kept):
            if _box_iou(cbox, prev[:4]) >= 0.55:
                if cand[5] != prev[5]:
                    kept[i] = (prev[0], prev[1], prev[2], prev[3], max(prev[4], cand[4]), "hybrid")
                merged = True
                break
        if not merged:
            kept.append(cand)

    # Prune parent containers that enclose 2+ child boxes (keep atomic controls only)
    atomic: list[tuple[int, int, int, int, float, str]] = []
    for i, item in enumerate(kept):
        child_count = sum(
            1 for j, other in enumerate(kept) if i != j and _contains(item[:4], other[:4])
        )
        if child_count >= 2:
            continue
        atomic.append(item)

    # Prune tiny inner sub-boxes (e.g. a small checkbox square inside a full checkbox button)
    final_boxes: list[tuple[int, int, int, int, float, str]] = []
    for i, item in enumerate(atomic):
        contained_in_button = any(
            i != j
            and _contains(other[:4], item[:4])
            and other[3] <= 125
            for j, other in enumerate(atomic)
        )
        if contained_in_button:
            continue
        final_boxes.append(item)

    # Deterministic reading-order sort (row bands of ~28px, then left-to-right)
    final_boxes.sort(key=lambda c: (c[1] // 28, c[0]))
    final_boxes = final_boxes[: min(max_boxes, len(TAG_ALPHABET))]

    result: list[PixelBox] = []
    for idx, (x, y, w, h, _score, cue) in enumerate(final_boxes):
        tag_id = TAG_ALPHABET[idx]
        result.append(
            PixelBox(
                tag_id=tag_id,
                x=int(x),
                y=int(y),
                w=int(w),
                h=int(h),
                cx=int(x + w // 2),
                cy=int(y + h // 2),
                xPct=(x / img_w) * 100.0,
                yPct=(y / img_h) * 100.0,
                wPct=(w / img_w) * 100.0,
                hPct=(h / img_h) * 100.0,
                cue_source=cue if cue in ("edge", "contrast", "hybrid") else "edge",
            )
        )
    return result


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
        "DejaVuSansMono-Bold.ttf",
    ):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_som_image(
    raw_image_path: Path,
    boxes: list[PixelBox],
    out_path: Path,
    target_width: int = 768,
    highlights: dict[str, str] | None = None,
    click_xy: tuple[int, int] | None = None,
    twin_pair: tuple[str, str, float] | None = None,
    stop_banner: str | None = None,
) -> tuple[int, int]:
    """Render high-legibility Set-of-Mark overlay (Stage-1 input OR Stage-2 Decision overlay)."""
    highlights = highlights or {}
    with Image.open(raw_image_path) as im:
        orig_w, orig_h = im.size
        scale = min(1.0, target_width / max(1, orig_w))
        new_w = max(1, int(round(orig_w * scale)))
        new_h = max(1, int(round(orig_h * scale)))
        canvas = im.convert("RGB").resize((new_w, new_h), Image.Resampling.LANCZOS)

    draw = ImageDraw.Draw(canvas)
    badge_font = _load_font(13)
    banner_font = _load_font(14)

    box_map = {b.tag_id: b for b in boxes}

    for b in boxes:
        x1 = int(round(b.x * scale))
        y1 = int(round(b.y * scale))
        x2 = int(round((b.x + b.w) * scale))
        y2 = int(round((b.y + b.h) * scale))

        hl = highlights.get(b.tag_id, "none")
        if hl == "selected":
            border_color = (47, 107, 69)
            badge_bg = (47, 107, 69)
            badge_fg = (255, 255, 255)
            width = 3
        elif hl in ("twin", "candidate"):
            border_color = (220, 60, 40) if hl == "twin" else (217, 140, 10)
            badge_bg = (255, 176, 32)
            badge_fg = (18, 17, 16)
            width = 3
        else:
            border_color = (40, 120, 210)
            badge_bg = (15, 14, 12)
            badge_fg = (246, 243, 234)
            width = 2

        draw.rectangle([x1, y1, x2, y2], outline=border_color, width=width)

        # Anchor tag pill slightly ABOVE the top-left corner so button text is NEVER covered!
        label = f"[{b.tag_id}]"
        tw = len(label) * 8 + 8
        th = 18
        bx1 = max(2, x1)
        by1 = max(2, y1 - th + 3)
        draw.rectangle([bx1, by1, bx1 + tw, by1 + th], fill=badge_bg, outline=border_color, width=1)
        draw.text((bx1 + 4, by1 + 2), label, fill=badge_fg, font=badge_font)

    # Optional Perceptual Twin Guard dashed connector
    if twin_pair and twin_pair[0] in box_map and twin_pair[1] in box_map:
        b1, b2 = box_map[twin_pair[0]], box_map[twin_pair[1]]
        p1 = (int(round(b1.cx * scale)), int(round(b1.cy * scale)))
        p2 = (int(round(b2.cx * scale)), int(round(b2.cy * scale)))
        steps = 18
        for s in range(0, steps, 2):
            t0 = s / steps
            t1 = min(1.0, (s + 1) / steps)
            sx0 = int(p1[0] + (p2[0] - p1[0]) * t0)
            sy0 = int(p1[1] + (p2[1] - p1[1]) * t0)
            sx1 = int(p1[0] + (p2[0] - p1[0]) * t1)
            sy1 = int(p1[1] + (p2[1] - p1[1]) * t1)
            draw.line([sx0, sy0, sx1, sy1], fill=(220, 50, 35), width=3)
        mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
        tag = f"TWIN SSIM {twin_pair[2]:.2f}"
        draw.rectangle([mx - 62, my - 11, mx + 62, my + 11], fill=(163, 36, 26), outline=(255, 176, 32), width=2)
        draw.text((mx - 54, my - 7), tag, fill=(255, 253, 248), font=badge_font)

    # Optional Click Reticle (placed BELOW selected box so it NEVER covers tag pills [A]..[Z]!)
    if click_xy is not None:
        cx = int(round(click_xy[0] * scale))
        cy = int(round(click_xy[1] * scale))
        r = 12
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(47, 107, 69), width=3)
        draw.line([cx - r - 5, cy, cx + r + 5, cy], fill=(255, 176, 32), width=2)
        draw.line([cx, cy - r - 5, cx, cy + r + 5], fill=(255, 176, 32), width=2)
        pill = f"CLICK ({click_xy[0]}, {click_xy[1]})"
        pill_w = len(pill) * 8 + 12
        pill_h = 20
        selected_box = next((b for b in boxes if highlights.get(b.tag_id) == "selected"), None)
        if selected_box is not None:
            sb_y1 = int(round(selected_box.y * scale))
            sb_y2 = int(round((selected_box.y + selected_box.h) * scale))
            sb_x1 = int(round(selected_box.x * scale))
            # Prefer neatly below the selected button; fall back to right-aligned above tag pill
            if sb_y2 + pill_h + 8 < new_h:
                py = sb_y2 + 5
                px = min(new_w - pill_w - 4, max(4, cx - pill_w // 2))
            else:
                py = max(4, sb_y1 - pill_h - 4)
                px = min(new_w - pill_w - 4, max(sb_x1 + 38, cx - pill_w // 2))
        else:
            px = min(new_w - pill_w - 4, max(4, cx - pill_w // 2))
            py = min(new_h - pill_h - 4, cy + 16)
        draw.rectangle([px, py, px + pill_w, py + pill_h], fill=(15, 14, 12), outline=(47, 107, 69), width=2)
        draw.text((px + 6, py + 3), pill, fill=(246, 243, 234), font=badge_font)

    # Optional Safe-Stop stamp pill in top-right corner (does not cover buttons!)
    if stop_banner:
        bw = min(new_w - 16, len(stop_banner) * 8 + 20)
        bx = new_w - bw - 8
        draw.rectangle([bx, 6, new_w - 8, 30], fill=(163, 36, 26), outline=(255, 176, 32), width=2)
        draw.text((bx + 10, 10), stop_banner, fill=(255, 253, 248), font=banner_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return new_w, new_h


def save_lossless_crop(
    raw_image_path: Path,
    box: PixelBox,
    out_path: Path,
    pad: int = 4,
    max_edge: int = 256,
) -> tuple[int, int]:
    """Crop lossless pixels of a single candidate control from the original full-res PNG."""
    with Image.open(raw_image_path) as im:
        w, h = im.size
        x1 = max(0, box.x - pad)
        y1 = max(0, box.y - pad)
        x2 = min(w, box.x + box.w + pad)
        y2 = min(h, box.y + box.h + pad)
        crop = im.convert("RGB").crop((x1, y1, x2, y2))
        if max(crop.size) > max_edge:
            scale = max_edge / max(crop.size)
            crop = crop.resize(
                (max(1, int(round(crop.width * scale))), max(1, int(round(crop.height * scale)))),
                Image.Resampling.LANCZOS,
            )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    crop.save(out_path)
    return crop.size
