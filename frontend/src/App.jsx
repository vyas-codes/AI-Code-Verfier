import { useState } from "react";

const API_BASE_URL = import.meta.env?.VITE_API_URL || "http://localhost:8000";

const DEFAULT_BACKEND_CODE = `def add(a: int, b: int) -> int:
    return a + b`;

const DEFAULT_BACKEND_TESTS = `def test_add():
    assert add(2, 3) == 5
    assert add(-1, 1) == 0`;

export default function App() {
  const [targetType, setTargetType] = useState("backend");

  // Code verification fields (backend / model)
  const [functionName, setFunctionName] = useState("add");
  const [code, setCode] = useState(DEFAULT_BACKEND_CODE);
  const [tests, setTests] = useState(DEFAULT_BACKEND_TESTS);
  const [timeoutSeconds, setTimeoutSeconds] = useState("5");

  // Frontend UI verification fields
  const [targetUrl, setTargetUrl] = useState("http://localhost:5173");
  const [expectedImagePath, setExpectedImagePath] = useState("expected.png");
  const [diffThreshold, setDiffThreshold] = useState("1.0");

  // Request & response state
  const [loading, setLoading] = useState(false);
  const [requestError, setRequestError] = useState(null);
  const [result, setResult] = useState(null);

  const isCodeTarget = targetType === "backend" || targetType === "model";

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setRequestError(null);
    setResult(null);

    const payload = isCodeTarget
      ? {
          target_type: targetType,
          function_name: functionName,
          code,
          tests,
          timeout_seconds: Number(timeoutSeconds) || 5.0,
        }
      : {
          target_type: "frontend",
          target_url: targetUrl,
          expected_image_path: expectedImagePath,
          diff_threshold: Number(diffThreshold),
        };

    try {
      const response = await fetch(`${API_BASE_URL}/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json();
      if (!response.ok) {
        const detail =
          typeof data?.detail === "string"
            ? data.detail
            : JSON.stringify(data?.detail || data);
        throw new Error(`HTTP ${response.status}: ${detail}`);
      }

      setResult(data);
    } catch (err) {
      setRequestError(err.message || "Verification request failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>AI Code Verifier — Phase 1</h1>
        <p className="subtitle">
          Deterministic verification: AST + isolated pytest for backend/model,
          Playwright + Pillow visual diff for frontend.
        </p>
      </header>

      <form className="card" onSubmit={handleSubmit}>
        <div className="field-group">
          <label htmlFor="target-type">Target Type</label>
          <select
            id="target-type"
            value={targetType}
            onChange={(e) => {
              setTargetType(e.target.value);
              setResult(null);
              setRequestError(null);
            }}
          >
            <option value="backend">backend</option>
            <option value="model">model</option>
            <option value="frontend">frontend</option>
          </select>
        </div>

        {isCodeTarget ? (
          <>
            <div className="field-row">
              <div className="field-group">
                <label htmlFor="function-name">Function Name</label>
                <input
                  id="function-name"
                  type="text"
                  value={functionName}
                  onChange={(e) => setFunctionName(e.target.value)}
                  required
                />
              </div>

              <div className="field-group">
                <label htmlFor="timeout-seconds">Timeout (seconds)</label>
                <input
                  id="timeout-seconds"
                  type="number"
                  step="0.5"
                  min="0.5"
                  max="60"
                  value={timeoutSeconds}
                  onChange={(e) => setTimeoutSeconds(e.target.value)}
                  required
                />
              </div>
            </div>

            <div className="field-group">
              <label htmlFor="candidate-code">Candidate Code</label>
              <textarea
                id="candidate-code"
                rows={7}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                required
              />
            </div>

            <div className="field-group">
              <label htmlFor="test-assertions">Pytest Assertions</label>
              <textarea
                id="test-assertions"
                rows={5}
                value={tests}
                onChange={(e) => setTests(e.target.value)}
                required
              />
            </div>
          </>
        ) : (
          <>
            <div className="field-group">
              <label htmlFor="target-url">Target URL</label>
              <input
                id="target-url"
                type="text"
                value={targetUrl}
                onChange={(e) => setTargetUrl(e.target.value)}
                placeholder="http://localhost:5173"
                required
              />
            </div>

            <div className="field-row">
              <div className="field-group">
                <label htmlFor="expected-image-path">Expected Image Path</label>
                <input
                  id="expected-image-path"
                  type="text"
                  value={expectedImagePath}
                  onChange={(e) => setExpectedImagePath(e.target.value)}
                  placeholder="expected.png"
                  required
                />
              </div>

              <div className="field-group">
                <label htmlFor="diff-threshold">Diff Threshold (%)</label>
                <input
                  id="diff-threshold"
                  type="number"
                  step="0.1"
                  min="0"
                  max="100"
                  value={diffThreshold}
                  onChange={(e) => setDiffThreshold(e.target.value)}
                  required
                />
              </div>
            </div>
          </>
        )}

        <button className="submit-btn" type="submit" disabled={loading}>
          {loading ? "Verifying..." : "Run Verification"}
        </button>
      </form>

      {requestError && (
        <div className="error-banner" role="alert">
          <strong>Request Error:</strong> {requestError}
        </div>
      )}

      {result && (
        <section className="card" aria-label="Verification Result">
          <div className="result-header">
            <span
              className={`status-badge ${
                result.status === "PASS" ? "status-pass" : "status-fail"
              }`}
            >
              {result.status}
            </span>
            <span className="meta-pill">Target: {result.target_type}</span>
            <span className="meta-pill">Stage: {result.stage}</span>
            <span className="meta-pill">Duration: {result.duration_ms} ms</span>
          </div>

          {result.failure_reason && (
            <p className="error-banner">
              <strong>Failure Reason:</strong> {result.failure_reason}
            </p>
          )}

          {result.static_result && (
            <div className="stage-section">
              <h3>Tier 0: Static AST Checks</h3>
              <div className="stat-grid">
                <div>Passed: {String(result.static_result.passed)}</div>
                <div>Syntax OK: {String(result.static_result.syntax_ok)}</div>
                <div>
                  Entrypoint Found: {String(result.static_result.entrypoint_found)}
                </div>
                <div>Duration: {result.static_result.duration_ms} ms</div>
              </div>
              {result.static_result.banned_violations?.length > 0 && (
                <ul className="error-list">
                  {result.static_result.banned_violations.map((v, idx) => (
                    <li key={idx}>{v}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {result.execution_result && (
            <div className="stage-section">
              <h3>Tier 1: Isolated Pytest Execution</h3>
              <div className="stat-grid">
                <div>Passed: {String(result.execution_result.passed)}</div>
                <div>Exit Code: {result.execution_result.exit_code ?? "N/A"}</div>
                <div>Timed Out: {String(result.execution_result.timed_out)}</div>
                <div>Duration: {result.execution_result.duration_ms} ms</div>
              </div>
              {result.execution_result.stdout && (
                <pre className="output-block">{result.execution_result.stdout}</pre>
              )}
              {result.execution_result.stderr && (
                <pre className="output-block">{result.execution_result.stderr}</pre>
              )}
            </div>
          )}

          {result.ui_capture_result && (
            <div className="stage-section">
              <h3>Frontend Capture (Playwright)</h3>
              <div className="stat-grid">
                <div>Passed: {String(result.ui_capture_result.passed)}</div>
                <div>Duration: {result.ui_capture_result.duration_ms} ms</div>
                <div>
                  Console Errors: {result.ui_capture_result.console_errors?.length ?? 0}
                </div>
                <div>
                  Page Errors: {result.ui_capture_result.page_errors?.length ?? 0}
                </div>
              </div>
              {(result.ui_capture_result.console_errors?.length > 0 ||
                result.ui_capture_result.page_errors?.length > 0) && (
                <ul className="error-list">
                  {result.ui_capture_result.console_errors?.map((err, i) => (
                    <li key={`c-${i}`}>Console: {err}</li>
                  ))}
                  {result.ui_capture_result.page_errors?.map((err, i) => (
                    <li key={`p-${i}`}>Page: {err}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {result.ui_compare_result && (
            <div className="stage-section">
              <h3>Visual Comparison (Pillow)</h3>
              <div className="stat-grid">
                <div>Passed: {String(result.ui_compare_result.passed)}</div>
                <div>
                  Mismatch: {result.ui_compare_result.mismatch_percentage}%
                </div>
                <div>
                  Similarity: {result.ui_compare_result.similarity_percentage}%
                </div>
                <div>Threshold: {result.ui_compare_result.threshold}%</div>
                <div>
                  Diff Pixels: {result.ui_compare_result.diff_pixels} /{" "}
                  {result.ui_compare_result.total_pixels}
                </div>
                <div>Duration: {result.ui_compare_result.duration_ms} ms</div>
              </div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
