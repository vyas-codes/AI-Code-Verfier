from app.verifier.tier0_static import run_static_checks


def test_valid_sync_and_async_entrypoints():
    code = """
def add(a: int, b: int) -> int:
    return a + b
"""
    result = run_static_checks(code, "add")
    assert result.passed is True
    assert result.syntax_ok is True
    assert result.entrypoint_found is True
    assert result.banned_violations == []
    assert result.error is None
    assert result.duration_ms >= 0.0

    async_code = """
async def fetch_score(x: float) -> float:
    return x * 2.0
"""
    async_result = run_static_checks(async_code, "fetch_score")
    assert async_result.passed is True
    assert async_result.entrypoint_found is True


def test_syntax_error_fails_fast():
    bad_code = "def broken(:\n    return 1\n"
    result = run_static_checks(bad_code, "broken")
    assert result.passed is False
    assert result.syntax_ok is False
    assert result.entrypoint_found is False
    assert result.error is not None
    assert "SyntaxError" in result.error


def test_missing_entrypoint_fails():
    code = """
def helper(x):
    return x + 1
"""
    result = run_static_checks(code, "predict")
    assert result.passed is False
    assert result.syntax_ok is True
    assert result.entrypoint_found is False
    assert result.error is not None
    assert "predict" in result.error


def test_banned_imports_and_calls_fail():
    code = """
import os
from subprocess import run

def run_cmd(cmd):
    eval("1 + 1")
    return os.name
"""
    result = run_static_checks(code, "run_cmd")
    assert result.passed is False
    assert result.syntax_ok is True
    assert result.entrypoint_found is True
    assert len(result.banned_violations) >= 3
    joined = " ".join(result.banned_violations)
    assert "os" in joined
    assert "subprocess" in joined
    assert "eval" in joined


def test_banned_dunder_import_and_exec():
    code = """
def sneaky(name):
    mod = __import__(name)
    exec("x = 1")
    return mod
"""
    result = run_static_checks(code, "sneaky")
    assert result.passed is False
    joined = " ".join(result.banned_violations)
    assert "__import__" in joined
    assert "exec" in joined
