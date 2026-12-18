import ast
import time

from app.schemas import StaticCheckResult

BANNED_MODULES: frozenset[str] = frozenset(
    {
        "os",
        "sys",
        "subprocess",
        "socket",
        "shutil",
        "ctypes",
        "importlib",
        "multiprocessing",
    }
)

BANNED_CALLS: frozenset[str] = frozenset(
    {
        "eval",
        "exec",
        "__import__",
        "compile",
    }
)


def _find_banned_violations(tree: ast.AST) -> list[str]:
    """Walk the AST and collect banned imports and dangerous function calls."""
    violations: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_module = alias.name.split(".")[0]
                if root_module in BANNED_MODULES:
                    violations.append(f"Banned import '{alias.name}' at line {node.lineno}")
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root_module = node.module.split(".")[0]
                if root_module in BANNED_MODULES:
                    violations.append(f"Banned import from '{node.module}' at line {node.lineno}")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in BANNED_CALLS:
                violations.append(f"Banned call '{node.func.id}()' at line {node.lineno}")
            elif isinstance(node.func, ast.Attribute) and node.func.attr in BANNED_CALLS:
                violations.append(f"Banned call '.{node.func.attr}()' at line {node.lineno}")

    return violations


def _has_entrypoint(tree: ast.Module, function_name: str) -> bool:
    """Check whether a function or async function with the target name is defined."""
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == function_name:
            return True
    return False


def run_static_checks(code: str, function_name: str) -> StaticCheckResult:
    """Run Tier 0 AST checks: syntax parse, entrypoint presence, and banned imports/calls."""
    start = time.perf_counter()

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return StaticCheckResult(
            passed=False,
            syntax_ok=False,
            entrypoint_found=False,
            error=f"SyntaxError at line {exc.lineno}: {exc.msg}",
            duration_ms=elapsed_ms,
        )

    entrypoint_found = _has_entrypoint(tree, function_name)
    banned_violations = _find_banned_violations(tree)

    errors: list[str] = []
    if not entrypoint_found:
        errors.append(f"Entrypoint function '{function_name}' not found.")
    if banned_violations:
        errors.append("; ".join(banned_violations))

    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
    return StaticCheckResult(
        passed=entrypoint_found and not banned_violations,
        syntax_ok=True,
        entrypoint_found=entrypoint_found,
        banned_violations=banned_violations,
        error=" | ".join(errors) if errors else None,
        duration_ms=elapsed_ms,
    )
