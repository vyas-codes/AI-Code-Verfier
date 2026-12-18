import subprocess
import sys
import tempfile
import time
from pathlib import Path

from app.schemas import ExecutionResult


def _decode_output(data: str | bytes | None) -> str:
    """Safely normalize subprocess stdout/stderr output to a string."""
    if data is None:
        return ""
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace")
    return data


def run_isolated_tests(
    code: str,
    tests: str,
    timeout_seconds: float = 5.0,
) -> ExecutionResult:
    """Execute candidate code and pytest assertions inside an isolated temporary directory."""
    start = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="ai_verifier_") as tmpdir:
        work_dir = Path(tmpdir)
        candidate_file = work_dir / "candidate.py"
        test_file = work_dir / "test_candidate.py"

        candidate_file.write_text(code, encoding="utf-8")
        test_content = f"from candidate import *\n\n{tests}\n"
        test_file.write_text(test_content, encoding="utf-8")

        try:
            completed = subprocess.run(
                [sys.executable, "-m", "pytest", str(test_file), "-v", "--tb=short"],
                cwd=str(work_dir),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
            passed = completed.returncode == 0
            error_msg = None
            if not passed:
                error_msg = f"pytest exited with code {completed.returncode}."
            return ExecutionResult(
                passed=passed,
                exit_code=completed.returncode,
                timed_out=False,
                stdout=completed.stdout,
                stderr=completed.stderr,
                error=error_msg,
                duration_ms=elapsed_ms,
            )
        except subprocess.TimeoutExpired as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
            return ExecutionResult(
                passed=False,
                exit_code=None,
                timed_out=True,
                stdout=_decode_output(exc.stdout),
                stderr=_decode_output(exc.stderr),
                error=f"Execution timed out after {timeout_seconds}s.",
                duration_ms=elapsed_ms,
            )
        except OSError as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
            return ExecutionResult(
                passed=False,
                exit_code=None,
                timed_out=False,
                error=f"Subprocess execution failed: {exc}",
                duration_ms=elapsed_ms,
            )
