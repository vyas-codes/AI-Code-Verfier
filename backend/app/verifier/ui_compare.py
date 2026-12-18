import time
from pathlib import Path
from typing import Optional

from PIL import Image, ImageChops

from app.schemas import UICompareResult


def compare_screenshots(
    actual_path: str | Path,
    expected_path: str | Path,
    threshold: float = 1.0,
    diff_output_path: Optional[str | Path] = None,
    pixel_tolerance: int = 0,
) -> UICompareResult:
    """Compare actual.png against expected.png and evaluate mismatch against threshold (%)."""
    start = time.perf_counter()
    actual_file = Path(actual_path)
    expected_file = Path(expected_path)

    if not actual_file.exists():
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return UICompareResult(
            passed=False,
            threshold=threshold,
            mismatch_percentage=100.0,
            similarity_percentage=0.0,
            error=f"Actual screenshot not found: '{actual_file}'",
            duration_ms=elapsed_ms,
        )

    if not expected_file.exists():
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return UICompareResult(
            passed=False,
            threshold=threshold,
            mismatch_percentage=100.0,
            similarity_percentage=0.0,
            error=f"Expected reference image not found: '{expected_file}'",
            duration_ms=elapsed_ms,
        )

    try:
        with Image.open(actual_file) as raw_actual, Image.open(expected_file) as raw_expected:
            actual_img = raw_actual.convert("RGBA")
            expected_img = raw_expected.convert("RGBA")
    except OSError as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return UICompareResult(
            passed=False,
            threshold=threshold,
            mismatch_percentage=100.0,
            similarity_percentage=0.0,
            error=f"Failed to open image(s): {exc}",
            duration_ms=elapsed_ms,
        )

    if actual_img.size != expected_img.size:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return UICompareResult(
            passed=False,
            threshold=threshold,
            mismatch_percentage=100.0,
            similarity_percentage=0.0,
            error=(
                f"Image dimensions differ: actual {actual_img.size} "
                f"vs expected {expected_img.size}"
            ),
            duration_ms=elapsed_ms,
        )

    diff = ImageChops.difference(actual_img, expected_img)
    diff_data = (
        diff.get_flattened_data()
        if hasattr(diff, "get_flattened_data")
        else diff.getdata()
    )
    total_pixels = actual_img.width * actual_img.height

    diff_pixels = sum(1 for pixel in diff_data if max(pixel) > pixel_tolerance)
    mismatch_percentage = (
        round((diff_pixels / total_pixels) * 100.0, 4) if total_pixels > 0 else 0.0
    )
    similarity_percentage = round(100.0 - mismatch_percentage, 4)
    passed = mismatch_percentage <= threshold

    saved_diff_path: Optional[str] = None
    if diff_output_path is not None:
        diff_file = Path(diff_output_path)
        diff_file.parent.mkdir(parents=True, exist_ok=True)
        highlight = actual_img.copy()
        highlight_pixels = highlight.load()
        width, height = actual_img.size
        diff_pixels_access = diff.load()
        for y in range(height):
            for x in range(width):
                r, g, b, a = diff_pixels_access[x, y]
                if max(r, g, b, a) > pixel_tolerance:
                    highlight_pixels[x, y] = (255, 0, 0, 255)
        highlight.save(diff_file)
        saved_diff_path = str(diff_file)

    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
    error_msg = None
    if not passed:
        error_msg = (
            f"Visual mismatch {mismatch_percentage}% exceeds threshold {threshold}%."
        )

    return UICompareResult(
        passed=passed,
        mismatch_percentage=mismatch_percentage,
        similarity_percentage=similarity_percentage,
        threshold=threshold,
        diff_pixels=diff_pixels,
        total_pixels=total_pixels,
        diff_image_path=saved_diff_path,
        error=error_msg,
        duration_ms=elapsed_ms,
    )
