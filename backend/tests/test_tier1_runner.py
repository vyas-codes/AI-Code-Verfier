from app.verifier.tier1_runner import run_isolated_tests


def test_passing_assertions():
    code = """
def add(a, b):
    return a + b
"""
    tests = """
def test_add_positive():
    assert add(2, 3) == 5

def test_add_negative():
    assert add(-1, 1) == 0
"""
    result = run_isolated_tests(code, tests, timeout_seconds=5.0)
    assert result.passed is True
    assert result.exit_code == 0
    assert result.timed_out is False
    assert result.error is None
    assert "2 passed" in result.stdout
    assert result.duration_ms > 0.0


def test_failing_logic_assertions():
    code = """
def add(a, b):
    return a - b
"""
    tests = """
def test_add():
    assert add(2, 3) == 5
"""
    result = run_isolated_tests(code, tests, timeout_seconds=5.0)
    assert result.passed is False
    assert result.exit_code == 1
    assert result.timed_out is False
    assert result.error is not None
    assert "1 failed" in result.stdout


def test_runtime_error_in_candidate():
    code = """
def divide(a, b):
    return a / b
"""
    tests = """
def test_divide_zero():
    assert divide(10, 0) == 0
"""
    result = run_isolated_tests(code, tests, timeout_seconds=5.0)
    assert result.passed is False
    assert result.timed_out is False
    assert "ZeroDivisionError" in result.stdout


def test_infinite_loop_timeout():
    code = """
def spin():
    while True:
        pass
"""
    tests = """
def test_spin():
    spin()
"""
    result = run_isolated_tests(code, tests, timeout_seconds=0.8)
    assert result.passed is False
    assert result.timed_out is True
    assert result.exit_code is None
    assert result.error is not None
    assert "timed out" in result.error.lower()
