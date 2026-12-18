from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

TargetType = Literal["backend", "model", "frontend"]
VerifyStatus = Literal["PASS", "FAIL"]


class VerifyRequest(BaseModel):
    """Unified Phase 1 verification request for backend, model, or frontend targets."""

    target_type: TargetType
    # Backend / model fields
    code: Optional[str] = None
    function_name: Optional[str] = None
    tests: Optional[str] = None
    timeout_seconds: float = Field(default=5.0, gt=0.0, le=60.0)

    # Frontend fields
    target_url: Optional[str] = None
    expected_image_path: Optional[str] = None
    diff_threshold: float = Field(
        default=1.0,
        ge=0.0,
        le=100.0,
        description="Maximum allowed mismatch percentage (0.0 to 100.0).",
    )
    diff_output_path: Optional[str] = None
    capture_timeout_ms: int = Field(default=10000, gt=0, le=60000)

    @model_validator(mode="after")
    def validate_target_fields(self) -> "VerifyRequest":
        if self.target_type in ("backend", "model"):
            if not self.code or not self.code.strip():
                raise ValueError("'code' is required for backend and model targets.")
            if not self.function_name or not self.function_name.strip():
                raise ValueError("'function_name' is required for backend and model targets.")
            if not self.tests or not self.tests.strip():
                raise ValueError("'tests' is required for backend and model targets.")
        elif self.target_type == "frontend":
            if not self.target_url or not self.target_url.strip():
                raise ValueError("'target_url' is required for frontend targets.")
            if not self.expected_image_path or not self.expected_image_path.strip():
                raise ValueError("'expected_image_path' is required for frontend targets.")
        return self


class StaticCheckResult(BaseModel):
    """Outcome of Tier 0 Python AST static verification."""

    passed: bool
    stage: str = "tier0_static"
    syntax_ok: bool
    entrypoint_found: bool
    banned_violations: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    duration_ms: float


class ExecutionResult(BaseModel):
    """Outcome of Tier 1 isolated subprocess pytest execution."""

    passed: bool
    stage: str = "tier1_runner"
    exit_code: Optional[int] = None
    timed_out: bool = False
    stdout: str = ""
    stderr: str = ""
    error: Optional[str] = None
    duration_ms: float


class UICaptureResult(BaseModel):
    """Outcome of headless Playwright screenshot and error capture."""

    passed: bool
    stage: str = "ui_capture"
    screenshot_path: Optional[str] = None
    console_errors: list[str] = Field(default_factory=list)
    page_errors: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    duration_ms: float


class UICompareResult(BaseModel):
    """Outcome of Pillow screenshot comparison against an expected reference image."""

    passed: bool
    stage: str = "ui_compare"
    mismatch_percentage: float = 0.0
    similarity_percentage: float = 100.0
    threshold: float = 1.0
    diff_pixels: int = 0
    total_pixels: int = 0
    diff_image_path: Optional[str] = None
    error: Optional[str] = None
    duration_ms: float


class VerifyResponse(BaseModel):
    """Structured Phase 1 verification verdict and per-stage diagnostics."""

    status: VerifyStatus
    target_type: TargetType
    stage: str
    failure_reason: Optional[str] = None
    duration_ms: float
    static_result: Optional[StaticCheckResult] = None
    execution_result: Optional[ExecutionResult] = None
    ui_capture_result: Optional[UICaptureResult] = None
    ui_compare_result: Optional[UICompareResult] = None
