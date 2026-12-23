"""Pure-Pixel Perceptual Twin Guard (Anti-Slip Defense for T2_duplicate).

Compares every Stage-1 candidate box against all other detected UI boxes on screen
using pure pixel structural similarity (SSIM + color consistency + aspect match).
If an identical twin button exists anywhere else on screen (SSIM >= threshold),
it is automatically routed into Stage-2 VisionPsy2 crop verification so a duplicate
target can NEVER slip past Stage-1!
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from schemas.contracts import PixelBox


def _compute_ssim_gray(img_a: np.ndarray, img_b: np.ndarray) -> float:
    """Compute Wang et al. SSIM on two aligned float32 grayscale patches."""
    a = img_a.astype(np.float64)
    b = img_b.astype(np.float64)
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2

    mu_a = cv2.GaussianBlur(a, (7, 7), 1.5)
    mu_b = cv2.GaussianBlur(b, (7, 7), 1.5)
    mu_a2 = mu_a * mu_a
    mu_b2 = mu_b * mu_b
    mu_ab = mu_a * mu_b

    sigma_a2 = cv2.GaussianBlur(a * a, (7, 7), 1.5) - mu_a2
    sigma_b2 = cv2.GaussianBlur(b * b, (7, 7), 1.5) - mu_b2
    sigma_ab = cv2.GaussianBlur(a * b, (7, 7), 1.5) - mu_ab

    num = (2.0 * mu_ab + c1) * (2.0 * sigma_ab + c2)
    den = (mu_a2 + mu_b2 + c1) * (sigma_a2 + sigma_b2 + c2)
    ssim_map = num / np.maximum(den, 1e-12)
    return float(np.clip(np.mean(ssim_map), 0.0, 1.0))


def _crop_bgr(bgr: np.ndarray, box: PixelBox, size: tuple[int, int] = (128, 44)) -> np.ndarray:
    h, w = bgr.shape[:2]
    x1 = max(0, box.x)
    y1 = max(0, box.y)
    x2 = min(w, box.x + box.w)
    y2 = min(h, box.y + box.h)
    patch = bgr[y1:y2, x1:x2]
    if patch.size == 0:
        return np.zeros((size[1], size[0], 3), dtype=np.uint8)
    return cv2.resize(patch, size, interpolation=cv2.INTER_AREA)


def compute_box_similarity(bgr: np.ndarray, a: PixelBox, b: PixelBox) -> float:
    """Pure-pixel perceptual similarity [0..1] combining geometry, luminance SSIM, and Lab color."""
    # Require compatible dimensions (identical twins share nearly identical dimensions)
    w_ratio = min(a.w, b.w) / max(1, max(a.w, b.w))
    h_ratio = min(a.h, b.h) / max(1, max(a.h, b.h))
    if w_ratio < 0.80 or h_ratio < 0.80:
        return 0.0

    pa = _crop_bgr(bgr, a)
    pb = _crop_bgr(bgr, b)

    ga = cv2.cvtColor(pa, cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(pb, cv2.COLOR_BGR2GRAY)
    ssim = _compute_ssim_gray(ga, gb)

    # Verify mean Lab color consistency so a red Reject button never looks like a green Approve button
    la = cv2.cvtColor(pa, cv2.COLOR_BGR2LAB).astype(np.float32)
    lb = cv2.cvtColor(pb, cv2.COLOR_BGR2LAB).astype(np.float32)
    mean_de = float(np.linalg.norm(la.mean(axis=(0, 1)) - lb.mean(axis=(0, 1))))
    color_factor = float(np.clip(1.0 - (mean_de / 60.0), 0.0, 1.0))

    return round(float(ssim * (0.75 + 0.25 * color_factor)), 4)


def find_perceptual_twins(
    raw_image_path: Path,
    candidate_ids: list[str],
    all_boxes: list[PixelBox],
    threshold: float = 0.85,
) -> tuple[list[str], dict[str, float], float | None]:
    """Return (added_twin_ids, {tag_id: ssim}, max_non_self_ssim)."""
    if not candidate_ids:
        return [], {}, None

    bgr = cv2.imread(str(raw_image_path))
    if bgr is None:
        return [], {}, None

    box_map = {b.tag_id: b for b in all_boxes}
    existing = set(candidate_ids)
    added: list[str] = []
    twin_scores: dict[str, float] = {}
    max_ssim = 0.0

    for cid in candidate_ids:
        cbox = box_map.get(cid)
        if not cbox:
            continue
        for other in all_boxes:
            if other.tag_id == cid:
                continue
            sim = compute_box_similarity(bgr, cbox, other)
            if sim > max_ssim:
                max_ssim = sim
            if sim >= threshold:
                twin_scores[other.tag_id] = max(twin_scores.get(other.tag_id, 0.0), sim)
                twin_scores[cid] = max(twin_scores.get(cid, 0.0), sim)
                if other.tag_id not in existing and other.tag_id not in added:
                    added.append(other.tag_id)

    return added, twin_scores, round(max_ssim, 2) if all_boxes else None


def compute_pixel_delta_pct(before_png: Path, after_png: Path) -> float:
    """Closed-loop visual change detector: percentage of pixels changed after click."""
    a = cv2.imread(str(before_png))
    b = cv2.imread(str(after_png))
    if a is None or b is None or a.shape != b.shape:
        return 0.0
    diff = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2)
    changed = np.count_nonzero(diff > 12)
    return round((changed / max(1, diff.size)) * 100.0, 2)
