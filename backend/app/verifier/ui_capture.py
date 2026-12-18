import time
from pathlib import Path
from typing import Optional

from app.schemas import UICaptureResult


def capture_screenshot(
    target_url: str,
    output_path: str | Path,
    timeout_ms: int = 10000,
    viewport_width: int = 1280,
    viewport_height: int = 720,
) -> UICaptureResult:
    """Capture a headless Chromium screenshot and collect console/page errors via Playwright."""
    start = time.perf_counter()
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return UICaptureResult(
            passed=False,
            error=(
                "Playwright is not installed in this environment. "
                "Install it with 'pip install playwright' and 'playwright install chromium'."
            ),
            duration_ms=elapsed_ms,
        )

    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(
                    viewport={"width": viewport_width, "height": viewport_height}
                )
                page.on(
                    "console",
                    lambda msg: console_errors.append(msg.text)
                    if msg.type == "error"
                    else None,
                )
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(target_url, wait_until="networkidle", timeout=timeout_ms)
                page.screenshot(path=str(output_file), full_page=True)
            finally:
                browser.close()
    except PlaywrightError as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        message = str(exc)
        if "Executable doesn't exist" in message or "browserType.launch" in message:
            friendly = (
                "Playwright browser binary is missing or could not launch. "
                "Run 'playwright install chromium'. "
                f"Details: {message}"
            )
        else:
            friendly = f"Playwright failed to capture '{target_url}': {message}"
        return UICaptureResult(
            passed=False,
            console_errors=console_errors,
            page_errors=page_errors,
            error=friendly,
            duration_ms=elapsed_ms,
        )
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return UICaptureResult(
            passed=False,
            console_errors=console_errors,
            page_errors=page_errors,
            error=f"Unexpected error during UI capture: {exc}",
            duration_ms=elapsed_ms,
        )

    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
    has_runtime_errors = bool(console_errors or page_errors)
    error_msg: Optional[str] = None
    if has_runtime_errors:
        error_msg = (
            f"Captured {len(console_errors)} console error(s) "
            f"and {len(page_errors)} page error(s)."
        )

    return UICaptureResult(
        passed=not has_runtime_errors,
        screenshot_path=str(output_file),
        console_errors=console_errors,
        page_errors=page_errors,
        error=error_msg,
        duration_ms=elapsed_ms,
    )
