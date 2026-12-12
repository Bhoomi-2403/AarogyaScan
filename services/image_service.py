"""OpenCV image preprocessing pipeline for medical prescriptions."""

from pathlib import Path
from typing import Any, Dict, Tuple

import cv2
import numpy as np
from PIL import Image, ImageOps


MAX_IMAGE_WIDTH = 1600


def _load_bgr_with_exif(image_path: Path) -> np.ndarray:
    """Load an image via Pillow (respecting EXIF orientation) and convert to OpenCV BGR."""
    with Image.open(image_path) as pil_img:
        pil_img = ImageOps.exif_transpose(pil_img)
        rgb = pil_img.convert("RGB")
        return cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)


def _resize_preserve_aspect(image: np.ndarray, max_width: int = MAX_IMAGE_WIDTH) -> Tuple[np.ndarray, bool]:
    """Downscale image if wider than max_width while preserving aspect ratio."""
    height, width = image.shape[:2]
    if width <= max_width:
        return image, False
    scale = max_width / float(width)
    new_size = (max_width, max(1, int(round(height * scale))))
    resized = cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)
    return resized, True


def _estimate_skew_angle(gray: np.ndarray) -> float:
    """Estimate slight document skew angle in degrees using foreground text contours."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary_inv = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Dilate slightly horizontally so text lines form cohesive blocks
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 3))
    dilated = cv2.dilate(binary_inv, kernel, iterations=1)

    coords = np.column_stack(np.where(dilated > 0))
    if len(coords) < 100:
        return 0.0

    # minAreaRect expects (x, y) order; np.where returns (row=y, col=x)
    points = coords[:, ::-1].astype(np.float32)
    angle = cv2.minAreaRect(points)[-1]

    if angle < -45.0:
        angle = -(90.0 + angle)
    else:
        angle = -angle

    # Guard against wild rotation on blank/noisy borders or vertical margins
    if abs(angle) < 0.4 or abs(angle) > 12.0:
        return 0.0
    return float(round(angle, 2))


def _rotate_image(image: np.ndarray, angle: float) -> np.ndarray:
    """Rotate grayscale image around its center with white border padding."""
    if angle == 0.0:
        return image
    height, width = image.shape[:2]
    center = (width / 2.0, height / 2.0)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        image,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=255,
    )


def preprocess_prescription_image(original_path: Path, processed_output_path: Path) -> Dict[str, Any]:
    """Run full OpenCV preprocessing and save the enhanced image for OCR and UI preview.

    Pipeline:
    1. Load with EXIF orientation correction
    2. Resize if width > 1600px
    3. Grayscale conversion
    4. Bilateral + light Gaussian denoising
    5. Skew estimation & deskew rotation
    6. Adaptive Gaussian thresholding
    """
    bgr = _load_bgr_with_exif(original_path)
    orig_h, orig_w = bgr.shape[:2]

    resized_bgr, was_resized = _resize_preserve_aspect(bgr, MAX_IMAGE_WIDTH)
    proc_h, proc_w = resized_bgr.shape[:2]

    gray = cv2.cvtColor(resized_bgr, cv2.COLOR_BGR2GRAY)

    # Bilateral filter suppresses background paper grain while preserving ink stroke edges
    denoised = cv2.bilateralFilter(gray, d=9, sigmaColor=55, sigmaSpace=55)

    skew_angle = _estimate_skew_angle(denoised)
    deskewed = _rotate_image(denoised, skew_angle)

    # Slight blur smooths threshold speckles before adaptive binarization
    smoothed = cv2.GaussianBlur(deskewed, (3, 3), 0)
    adaptive = cv2.adaptiveThreshold(
        smoothed,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=31,
        C=12,
    )

    processed_output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(processed_output_path), adaptive)

    steps_applied = ["grayscale", "bilateral_denoise", "adaptive_threshold"]
    if was_resized:
        steps_applied.insert(0, f"resize_max_{MAX_IMAGE_WIDTH}px")
    if skew_angle != 0.0:
        steps_applied.append("deskew")

    return {
        "original_dimensions": [int(orig_w), int(orig_h)],
        "processed_dimensions": [int(proc_w), int(proc_h)],
        "skew_angle_deg": skew_angle,
        "steps_applied": steps_applied,
    }
