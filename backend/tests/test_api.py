from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.schemas import UICaptureResult

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_verify_backend_pass():
    payload = {
        "target_type": "backend",
        "code": "def multiply(a, b):\n    return a * b\n",
        "function_name": "multiply",
        "tests": "def test_multiply():\n    assert multiply(3, 4) == 12\n",
        "timeout_seconds": 5.0,
    }
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PASS"
    assert data["target_type"] == "backend"
    assert data["stage"] == "tier1_runner"
    assert data["static_result"]["passed"] is True
    assert data["execution_result"]["passed"] is True


def test_verify_model_pass():
    payload = {
        "target_type": "model",
        "code": "def predict_risk(score):\n    return 'HIGH' if score >= 0.8 else 'LOW'\n",
        "function_name": "predict_risk",
        "tests": "def test_predict():\n    assert predict_risk(0.9) == 'HIGH'\n    assert predict_risk(0.2) == 'LOW'\n",
    }
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PASS"
    assert data["target_type"] == "model"
    assert data["stage"] == "tier1_runner"


def test_verify_backend_fails_at_tier0_on_banned_import():
    payload = {
        "target_type": "backend",
        "code": "import os\ndef bad():\n    return os.getcwd()\n",
        "function_name": "bad",
        "tests": "def test_bad():\n    assert bad() != ''\n",
    }
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "FAIL"
    assert data["stage"] == "tier0_static"
    assert data["execution_result"] is None


def test_verify_frontend_pass_with_mocked_browser(tmp_path: Path):
    expected = tmp_path / "expected.png"
    captured = tmp_path / "captured.png"
    Image.new("RGBA", (24, 24), (100, 150, 200, 255)).save(expected)
    Image.new("RGBA", (24, 24), (100, 150, 200, 255)).save(captured)

    mock_capture = UICaptureResult(
        passed=True,
        screenshot_path=str(captured),
        console_errors=[],
        page_errors=[],
        duration_ms=10.0,
    )

    payload = {
        "target_type": "frontend",
        "target_url": "http://localhost:5173",
        "expected_image_path": str(expected),
        "diff_threshold": 1.0,
    }

    with patch("app.verifier.pipeline.capture_screenshot", return_value=mock_capture):
        response = client.post("/verify", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PASS"
    assert data["target_type"] == "frontend"
    assert data["stage"] == "ui_compare"
    assert data["ui_compare_result"]["mismatch_percentage"] == 0.0


def test_verify_invalid_payloads_return_422():
    # Missing code/tests for backend
    res_missing_backend = client.post(
        "/verify",
        json={"target_type": "backend", "function_name": "fn"},
    )
    assert res_missing_backend.status_code == 422

    # Missing target_url for frontend
    res_missing_frontend = client.post(
        "/verify",
        json={"target_type": "frontend", "expected_image_path": "expected.png"},
    )
    assert res_missing_frontend.status_code == 422

    # Unknown target_type
    res_unknown = client.post(
        "/verify",
        json={"target_type": "database"},
    )
    assert res_unknown.status_code == 422
