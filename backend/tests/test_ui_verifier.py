from pathlib import Path
from unittest.mock import patch

from PIL import Image

from app.schemas import UICaptureResult, VerifyRequest
from app.verifier.pipeline import run_verification_pipeline
from app.verifier.ui_compare import compare_screenshots


def _create_solid_png(path: Path, size: tuple[int, int], color: tuple[int, int, int, int]) -> None:
    img = Image.new("RGBA", size, color)
    img.save(path)


def test_compare_identical_images_passes(tmp_path: Path):
    actual = tmp_path / "actual.png"
    expected = tmp_path / "expected.png"
    _create_solid_png(actual, (20, 20), (10, 20, 30, 255))
    _create_solid_png(expected, (20, 20), (10, 20, 30, 255))

    result = compare_screenshots(actual, expected, threshold=0.5)
    assert result.passed is True
    assert result.mismatch_percentage == 0.0
    assert result.similarity_percentage == 100.0
    assert result.diff_pixels == 0
    assert result.total_pixels == 400
    assert result.error is None


def test_compare_differing_images_fails_and_saves_diff(tmp_path: Path):
    actual = tmp_path / "actual.png"
    expected = tmp_path / "expected.png"
    diff_out = tmp_path / "diff.png"

    _create_solid_png(expected, (10, 10), (0, 0, 0, 255))
    img_actual = Image.new("RGBA", (10, 10), (0, 0, 0, 255))
    # Modify 10 out of 100 pixels -> 10% mismatch
    for x in range(10):
        img_actual.putpixel((x, 0), (255, 255, 255, 255))
    img_actual.save(actual)

    result = compare_screenshots(
        actual,
        expected,
        threshold=5.0,
        diff_output_path=diff_out,
    )
    assert result.passed is False
    assert result.diff_pixels == 10
    assert result.total_pixels == 100
    assert result.mismatch_percentage == 10.0
    assert result.similarity_percentage == 90.0
    assert diff_out.exists()
    assert result.diff_image_path == str(diff_out)
    assert result.error is not None


def test_compare_dimension_mismatch_fails(tmp_path: Path):
    actual = tmp_path / "actual.png"
    expected = tmp_path / "expected.png"
    _create_solid_png(actual, (10, 10), (0, 0, 0, 255))
    _create_solid_png(expected, (20, 20), (0, 0, 0, 255))

    result = compare_screenshots(actual, expected, threshold=1.0)
    assert result.passed is False
    assert result.mismatch_percentage == 100.0
    assert result.error is not None
    assert "dimensions differ" in result.error.lower()


def test_compare_missing_expected_image_fails(tmp_path: Path):
    actual = tmp_path / "actual.png"
    _create_solid_png(actual, (10, 10), (0, 0, 0, 255))

    result = compare_screenshots(actual, tmp_path / "does_not_exist.png", threshold=1.0)
    assert result.passed is False
    assert result.error is not None
    assert "not found" in result.error.lower()


def test_frontend_pipeline_passes_with_mocked_capture(tmp_path: Path):
    expected = tmp_path / "expected.png"
    captured = tmp_path / "captured.png"
    _create_solid_png(expected, (16, 16), (40, 80, 120, 255))
    _create_solid_png(captured, (16, 16), (40, 80, 120, 255))

    mocked_capture = UICaptureResult(
        passed=True,
        screenshot_path=str(captured),
        console_errors=[],
        page_errors=[],
        duration_ms=12.5,
    )

    request = VerifyRequest(
        target_type="frontend",
        target_url="http://localhost:5173",
        expected_image_path=str(expected),
        diff_threshold=1.0,
    )

    with patch("app.verifier.pipeline.capture_screenshot", return_value=mocked_capture):
        response = run_verification_pipeline(request)

    assert response.status == "PASS"
    assert response.stage == "ui_compare"
    assert response.ui_capture_result is not None
    assert response.ui_compare_result is not None
    assert response.ui_compare_result.mismatch_percentage == 0.0


def test_frontend_pipeline_fails_on_console_errors(tmp_path: Path):
    expected = tmp_path / "expected.png"
    captured = tmp_path / "captured.png"
    _create_solid_png(expected, (16, 16), (40, 80, 120, 255))
    _create_solid_png(captured, (16, 16), (40, 80, 120, 255))

    mocked_capture = UICaptureResult(
        passed=False,
        screenshot_path=str(captured),
        console_errors=["Uncaught ReferenceError: foo is not defined"],
        page_errors=[],
        error="Captured 1 console error(s) and 0 page error(s).",
        duration_ms=15.0,
    )

    request = VerifyRequest(
        target_type="frontend",
        target_url="http://localhost:5173",
        expected_image_path=str(expected),
        diff_threshold=1.0,
    )

    with patch("app.verifier.pipeline.capture_screenshot", return_value=mocked_capture):
        response = run_verification_pipeline(request)

    assert response.status == "FAIL"
    assert response.stage == "ui_capture"
    assert response.ui_capture_result is not None
    assert len(response.ui_capture_result.console_errors) == 1
    assert response.ui_compare_result is None


def test_capture_handles_missing_playwright_cleanly(tmp_path: Path):
    import builtins
    from app.verifier.ui_capture import capture_screenshot

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name.startswith("playwright"):
            raise ImportError("No module named 'playwright'")
        return real_import(name, *args, **kwargs)

    with patch("builtins.__import__", side_effect=fake_import):
        result = capture_screenshot("http://localhost:5173", tmp_path / "out.png")

    assert result.passed is False
    assert result.error is not None
    assert "playwright" in result.error.lower()
