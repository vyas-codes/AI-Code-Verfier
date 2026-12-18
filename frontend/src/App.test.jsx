import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";

describe("App", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("switches between code and frontend target forms", async () => {
    const user = userEvent.setup();
    render(<App />);

    // Default is backend
    expect(screen.getByLabelText(/Function Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Candidate Code/i)).toBeInTheDocument();
    expect(screen.queryByLabelText(/Target URL/i)).not.toBeInTheDocument();

    // Switch to model -> still shows code fields
    await user.selectOptions(screen.getByLabelText(/Target Type/i), "model");
    expect(screen.getByLabelText(/Candidate Code/i)).toBeInTheDocument();

    // Switch to frontend -> shows UI fields instead of code fields
    await user.selectOptions(screen.getByLabelText(/Target Type/i), "frontend");
    expect(screen.getByLabelText(/Target URL/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Expected Image Path/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Diff Threshold/i)).toBeInTheDocument();
    expect(screen.queryByLabelText(/Candidate Code/i)).not.toBeInTheDocument();
  });

  it("submits backend verification and renders PASS result", async () => {
    const user = userEvent.setup();
    const mockResponse = {
      status: "PASS",
      target_type: "backend",
      stage: "tier1_runner",
      failure_reason: null,
      duration_ms: 42.5,
      static_result: {
        passed: true,
        stage: "tier0_static",
        syntax_ok: true,
        entrypoint_found: true,
        banned_violations: [],
        error: null,
        duration_ms: 0.4,
      },
      execution_result: {
        passed: true,
        stage: "tier1_runner",
        exit_code: 0,
        timed_out: false,
        stdout: "2 passed in 0.03s",
        stderr: "",
        error: null,
        duration_ms: 41.9,
      },
    };

    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => mockResponse,
    });

    render(<App />);
    await user.click(screen.getByRole("button", { name: /Run Verification/i }));

    await waitFor(() => {
      expect(screen.getByText("PASS")).toBeInTheDocument();
    });

    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const [url, options] = fetchSpy.mock.calls[0];
    expect(url).toMatch(/\/verify$/);
    expect(options.method).toBe("POST");
    const sentBody = JSON.parse(options.body);
    expect(sentBody.target_type).toBe("backend");
    expect(sentBody.function_name).toBe("add");

    expect(screen.getByText(/Stage: tier1_runner/i)).toBeInTheDocument();
    expect(screen.getByText(/2 passed in 0.03s/i)).toBeInTheDocument();
  });

  it("submits frontend verification and renders FAIL result with console errors and diff stats", async () => {
    const user = userEvent.setup();
    const mockResponse = {
      status: "FAIL",
      target_type: "frontend",
      stage: "ui_compare",
      failure_reason: "Visual mismatch 12.5% exceeds threshold 1.0%.",
      duration_ms: 210.2,
      ui_capture_result: {
        passed: true,
        stage: "ui_capture",
        screenshot_path: "/tmp/actual.png",
        console_errors: ["Warning: minor error"],
        page_errors: [],
        error: null,
        duration_ms: 180.0,
      },
      ui_compare_result: {
        passed: false,
        stage: "ui_compare",
        mismatch_percentage: 12.5,
        similarity_percentage: 87.5,
        threshold: 1.0,
        diff_pixels: 125,
        total_pixels: 1000,
        diff_image_path: null,
        error: "Visual mismatch 12.5% exceeds threshold 1.0%.",
        duration_ms: 30.2,
      },
    };

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => mockResponse,
    });

    render(<App />);
    await user.selectOptions(screen.getByLabelText(/Target Type/i), "frontend");
    await user.click(screen.getByRole("button", { name: /Run Verification/i }));

    await waitFor(() => {
      expect(screen.getByText("FAIL")).toBeInTheDocument();
    });

    expect(screen.getByText(/Stage: ui_compare/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Visual mismatch 12.5% exceeds threshold 1.0%/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Mismatch: 12.5%/i)).toBeInTheDocument();
    expect(screen.getByText(/Console: Warning: minor error/i)).toBeInTheDocument();
  });
});
