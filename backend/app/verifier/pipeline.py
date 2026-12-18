import tempfile
import time
from pathlib import Path

from app.schemas import VerifyRequest, VerifyResponse
from app.verifier.tier0_static import run_static_checks
from app.verifier.tier1_runner import run_isolated_tests
from app.verifier.ui_capture import capture_screenshot
from app.verifier.ui_compare import compare_screenshots


def _verify_code_target(request: VerifyRequest, start_time: float) -> VerifyResponse:
    """Run Tier 0 (AST) followed by Tier 1 (pytest subprocess) for backend/model code."""
    static_result = run_static_checks(
        code=request.code or "",
        function_name=request.function_name or "",
    )
    if not static_result.passed:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 3)
        return VerifyResponse(
            status="FAIL",
            target_type=request.target_type,
            stage="tier0_static",
            failure_reason=static_result.error or "Static AST checks failed.",
            duration_ms=elapsed_ms,
            static_result=static_result,
        )

    execution_result = run_isolated_tests(
        code=request.code or "",
        tests=request.tests or "",
        timeout_seconds=request.timeout_seconds,
    )
    elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 3)

    if not execution_result.passed:
        return VerifyResponse(
            status="FAIL",
            target_type=request.target_type,
            stage="tier1_runner",
            failure_reason=execution_result.error or "Test execution failed.",
            duration_ms=elapsed_ms,
            static_result=static_result,
            execution_result=execution_result,
        )

    return VerifyResponse(
        status="PASS",
        target_type=request.target_type,
        stage="tier1_runner",
        duration_ms=elapsed_ms,
        static_result=static_result,
        execution_result=execution_result,
    )


def _verify_frontend_target(request: VerifyRequest, start_time: float) -> VerifyResponse:
    """Run Playwright UI capture followed by Pillow screenshot comparison."""
    with tempfile.TemporaryDirectory(prefix="ai_ui_verifier_") as tmpdir:
        actual_path = Path(tmpdir) / "actual.png"
        capture_result = capture_screenshot(
            target_url=request.target_url or "",
            output_path=actual_path,
            timeout_ms=request.capture_timeout_ms,
        )

        if not capture_result.passed:
            elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 3)
            return VerifyResponse(
                status="FAIL",
                target_type=request.target_type,
                stage="ui_capture",
                failure_reason=capture_result.error or "UI screenshot capture failed.",
                duration_ms=elapsed_ms,
                ui_capture_result=capture_result,
            )

        if capture_result.console_errors or capture_result.page_errors:
            elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 3)
            return VerifyResponse(
                status="FAIL",
                target_type=request.target_type,
                stage="ui_capture",
                failure_reason=(
                    f"Captured {len(capture_result.console_errors)} console error(s) "
                    f"and {len(capture_result.page_errors)} page error(s)."
                ),
                duration_ms=elapsed_ms,
                ui_capture_result=capture_result,
            )

        screenshot_to_compare = capture_result.screenshot_path or str(actual_path)
        compare_result = compare_screenshots(
            actual_path=screenshot_to_compare,
            expected_path=request.expected_image_path or "",
            threshold=request.diff_threshold,
            diff_output_path=request.diff_output_path,
        )
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 3)

        if not compare_result.passed:
            return VerifyResponse(
                status="FAIL",
                target_type=request.target_type,
                stage="ui_compare",
                failure_reason=compare_result.error or "Visual comparison failed.",
                duration_ms=elapsed_ms,
                ui_capture_result=capture_result,
                ui_compare_result=compare_result,
            )

        return VerifyResponse(
            status="PASS",
            target_type=request.target_type,
            stage="ui_compare",
            duration_ms=elapsed_ms,
            ui_capture_result=capture_result,
            ui_compare_result=compare_result,
        )


def run_verification_pipeline(request: VerifyRequest) -> VerifyResponse:
    """Dispatch verification by target_type: backend/model -> AST+pytest, frontend -> UI."""
    start_time = time.perf_counter()
    if request.target_type in ("backend", "model"):
        return _verify_code_target(request, start_time)
    return _verify_frontend_target(request, start_time)
