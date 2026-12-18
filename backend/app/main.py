from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import VerifyRequest, VerifyResponse
from app.verifier.pipeline import run_verification_pipeline

app = FastAPI(
    title="AI Code Verifier — Phase 1",
    description="Deterministic-first verification pipeline for backend, model, and frontend targets.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check endpoint."""
    return {"status": "ok"}


@app.post("/verify", response_model=VerifyResponse)
def verify(request: VerifyRequest) -> VerifyResponse:
    """Run deterministic Phase 1 verification for backend, model, or frontend targets."""
    return run_verification_pipeline(request)
