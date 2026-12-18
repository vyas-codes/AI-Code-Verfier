# AI Code Verifier — Phase 1

A deterministic-first verification service for AI-generated code changes, split by target type:

- **`backend` / `model` targets:** Verified directly via Python AST static checks (Tier 0) followed by isolated `subprocess` + `pytest` execution with timeout (Tier 1).
- **`frontend` targets:** Verified via headless Playwright screenshot + console/page error capture followed by Pillow pixel comparison against an expected reference image.

## Phase 1 Scope

Phase 1 implements a clean, easy-to-debug vertical slice:
- FastAPI service (`GET /health`, `POST /verify`) with Pydantic schemas
- Tier 0 AST checks (`ast.parse`, entrypoint presence, banned imports/calls)
- Tier 1 isolated `pytest` runner (`tempfile.TemporaryDirectory`, `subprocess.run(..., timeout=...)`)
- Frontend UI capture (`playwright`) & image comparison (`Pillow`)
- React + Vite inspection UI and Vitest component tests
- GitHub Actions CI running `pytest` and `vitest run`

> **Note:** Future sprints (Redis/caching, mutation testing with `mutmut`, LLM/VLM layers, autonomous retry loops, benchmark harnesses, Docker-in-Docker orchestration) are intentionally **not** built in Phase 1.

## Setup & Local Development

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
# Optional, required only for live frontend screenshot capture:
playwright install chromium

uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

## Running Tests

### Backend (`pytest`)

```bash
cd backend
python -m pytest -v
```

### Frontend (`Vitest`)

```bash
cd frontend
npx vitest run
```
