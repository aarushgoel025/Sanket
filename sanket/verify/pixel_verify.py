"""Post-augmentation pixel-level image integrity and readability verifier.

Inspects the final rendered and augmented PNG file on disk (after perspective warp,
lighting shadows, blur, noise, and JPEG compression) to verify:
1. Exact viewport dimensions and zero disallowed PNG metadata chunks.
2. Evidence ROIs retain sufficient visual contrast for legibility.
3. Target arrow pixels exhibit non-degenerate ink stroke density.
4. Closure marks display visible red closure pixels and notices display high-luminance amber.
"""

from __future__ import annotations

import struct
from pathlib import Path

import cv2
import numpy as np

from sanket.schema import ElementGeo, Geometry, Scene, Task

_DISALLOWED_PNG_CHUNKS = frozenset({"tEXt", "zTXt", "iTXt", "eXIf", "tIME"})


def _png_has_metadata_chunks(png_bytes: bytes) -> list[str]:
    """Scan PNG byte stream for disallowed metadata chunk identifiers."""
    if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return ["invalid_png_header"]

    pos = 8
    found: list[str] = []
    while pos + 8 <= len(png_bytes):
        length = struct.unpack(">I", png_bytes[pos : pos + 4])[0]
        chunk_type = png_bytes[pos + 4 : pos + 8].decode("latin-1", errors="replace")
        if chunk_type in _DISALLOWED_PNG_CHUNKS:
            found.append(chunk_type)
        pos += 12 + length
    return found


def _crop_roi(img: np.ndarray, bbox: tuple[float, float, float, float] | list[float]) -> np.ndarray:
    """Safely slice image array to clamped element bounding box."""
    h, w = img.shape[:2]
    x, y, bw, bh = bbox
    x1 = max(0, int(np.floor(x)))
    y1 = max(0, int(np.floor(y)))
    x2 = min(w, int(np.ceil(x + bw)))
    y2 = min(h, int(np.ceil(y + bh)))
    if x2 <= x1 or y2 <= y1:
        return img[0:0, 0:0]
    return img[y1:y2, x1:x2]


def _roi_contrast(roi_rgb: np.ndarray) -> float:
    """Compute luminance standard deviation inside an RGB ROI."""
    if roi_rgb.size == 0:
        return 0.0
    gray = cv2.cvtColor(roi_rgb, cv2.COLOR_RGB2GRAY)
    return float(np.std(gray))


def _select_evidence_rois(
    scene: Scene,
    task: Task,
    geometry_after_augment: Geometry,
) -> list[ElementGeo]:
    """Select critical evidence ROIs matching visibility checks."""
    if task.qtype == "ABSENT":
        return [e for e in geometry_after_augment.elements if e.role == "label"]

    tid = task.target_dest_id
    evidence = [
        e
        for e in geometry_after_augment.elements
        if e.role in ("label", "arrow") and e.dest_id == tid
    ]
    target_closed = any(e.dest_id == tid and e.status == "closed" for e in scene.entries)
    if task.qtype == "CLOSURE" or target_closed:
        evidence.extend(
            e
            for e in geometry_after_augment.elements
            if e.role == "closed_mark" and e.dest_id == tid
        )
    if task.qtype == "OVERRIDE":
        evidence.extend(
            e
            for e in geometry_after_augment.elements
            if e.role == "notice" and (e.dest_id == tid or e.dest_id is None)
        )
    return evidence


def pixel_ok(
    image_path: Path | str,
    scene: Scene,
    task: Task,
    geometry_after_augment: Geometry,
    expected_size: tuple[int, int] = (1280, 720),
    min_contrast_std: float = 10.0,
) -> tuple[bool, float, str]:
    """Inspect final PNG pixels after augmentations to catch visual corruption.

    Returns:
        Tuple of (is_pixel_valid, mean_evidence_contrast, failure_reason).
    """
    img_path = Path(image_path)
    if not img_path.exists():
        return False, 0.0, f"Output PNG missing at '{img_path}'"

    raw_bytes = img_path.read_bytes()
    bad_chunks = _png_has_metadata_chunks(raw_bytes)
    if bad_chunks:
        return False, 0.0, f"PNG metadata chunks leaked: {', '.join(bad_chunks)}"

    bgr = cv2.imdecode(np.frombuffer(raw_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if bgr is None:
        return False, 0.0, f"Unreadable PNG pixel buffer at '{img_path}'"
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    exp_w, exp_h = expected_size
    if rgb.shape[1] != exp_w or rgb.shape[0] != exp_h:
        return (
            False,
            0.0,
            f"Unexpected PNG resolution {rgb.shape[1]}x{rgb.shape[0]} (expected {exp_w}x{exp_h})",
        )

    evidence = _select_evidence_rois(scene, task, geometry_after_augment)
    if not evidence:
        return False, 0.0, "No evidence ROIs present for pixel verification"

    contrasts: list[float] = []
    for elem in evidence:
        roi = _crop_roi(rgb, elem.bbox)
        if roi.size == 0 or roi.shape[0] < 4 or roi.shape[1] < 4:
            return False, 0.0, f"Degenerate cropped ROI for role '{elem.role}'"

        contrast = _roi_contrast(roi)
        contrasts.append(contrast)
        if contrast < min_contrast_std:
            return (
                False,
                round(float(np.mean(contrasts)), 3),
                f"Low pixel contrast ({contrast:.1f} < {min_contrast_std}) on '{elem.role}'",
            )

        # Verify arrow foreground stroke density via Otsu thresholding
        if elem.role == "arrow":
            gray = cv2.cvtColor(roi, cv2.COLOR_RGB2GRAY)
            _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            fg_ratio = float(np.mean(mask > 0))
            stroke_ratio = min(fg_ratio, 1.0 - fg_ratio)
            if stroke_ratio < 0.03:
                return (
                    False,
                    round(float(np.mean(contrasts)), 3),
                    f"Missing arrow stroke pixels in '{elem.role}' ROI (ratio={stroke_ratio:.3f})",
                )

        # Verify red overlay presence on closed_mark ROIs
        if elem.role == "closed_mark":
            r_ch = roi[:, :, 0].astype(np.int16)
            g_ch = roi[:, :, 1].astype(np.int16)
            b_ch = roi[:, :, 2].astype(np.int16)
            red_ratio = float(np.mean((r_ch - g_ch > 25) & (r_ch - b_ch > 25)))
            if red_ratio < 0.03:
                return (
                    False,
                    round(float(np.mean(contrasts)), 3),
                    f"Closed badge lacks red overlay pixels (red_ratio={red_ratio:.3f})",
                )

        # Verify yellow/amber panel visibility on temporary notices
        if elem.role == "notice":
            mean_rgb = roi.reshape(-1, 3).mean(axis=0)
            if mean_rgb[0] < mean_rgb[2] + 15.0:
                return (
                    False,
                    round(float(np.mean(contrasts)), 3),
                    "Temporary notice ROI lacks amber/yellow contrast",
                )

    mean_contrast = round(float(np.mean(contrasts)), 3) if contrasts else 0.0
    return True, mean_contrast, ""


__all__ = ["pixel_ok"]
