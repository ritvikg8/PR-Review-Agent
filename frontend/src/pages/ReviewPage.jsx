import React, { useState } from "react";
import ToolCards from "../components/ToolCards.jsx";
import ExecutionTrace from "../components/ExecutionTrace.jsx";
import FindingsDashboard from "../components/FindingsDashboard.jsx";
import ReviewSummary from "../components/ReviewSummary.jsx";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export default function ReviewPage() {
  const [prUrl, setPrUrl] = useState("");
  const [focus, setFocus] = useState("Bugs");
  const [maxSteps, setMaxSteps] = useState(6);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [liveTrace, setLiveTrace] = useState([]);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setResult(null);
    setIsLoading(true);
    setLiveTrace([
      {
        step: 1,
        tool_name: "agent_init",
        status: "success",
        description: `Starting Gemini review on ${prUrl} (Focus: ${focus})...`,
      },
    ]);

    try {
      const response = await fetch(`${API_BASE}/api/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          pr_url: prUrl.trim(),
          focus,
          max_steps: Number(maxSteps),
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Failed to review pull request.");
      }

      setLiveTrace(data.trace || []);
      setResult(data);
    } catch (err) {
      setError(err.message || "Unexpected error communicating with backend.");
    } finally {
      setIsLoading(false);
    }
  }

  function handleReset() {
    setResult(null);
    setError("");
    setLiveTrace([]);
    setPrUrl("");
  }

  return (
    <div className="container">
      <header className="hero">
        <div className="hero-badge">Read-Only AI Code Auditor</div>
        <h1>PR Review Agent</h1>
        <p className="hero-subtitle">
          Analyze public GitHub Pull Requests for bugs, security vulnerabilities,
          and Python style issues using Gemini tool calling and Ruff static
          analysis.
        </p>
      </header>

      {!result && (
        <>
          <form className="panel form-panel" onSubmit={handleSubmit}>
            <div className="form-group">
              <label htmlFor="pr-url">GitHub Pull Request URL</label>
              <input
                id="pr-url"
                type="url"
                required
                placeholder="https://github.com/owner/repository/pull/1"
                value={prUrl}
                onChange={(e) => setPrUrl(e.target.value)}
                disabled={isLoading}
              />
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="focus-select">Review Focus</label>
                <select
                  id="focus-select"
                  value={focus}
                  onChange={(e) => setFocus(e.target.value)}
                  disabled={isLoading}
                >
                  <option value="Bugs">Bugs</option>
                  <option value="Security">Security</option>
                  <option value="Style">Style</option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="steps-select">Maximum Agent Steps</label>
                <select
                  id="steps-select"
                  value={maxSteps}
                  onChange={(e) => setMaxSteps(Number(e.target.value))}
                  disabled={isLoading}
                >
                  {[1, 2, 3, 4, 5, 6].map((num) => (
                    <option key={num} value={num}>
                      {num} {num === 1 ? "Step" : "Steps"}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {error && <div className="error-banner">{error}</div>}

            <button type="submit" className="btn-primary" disabled={isLoading}>
              {isLoading ? "Reviewing Pull Request..." : "Review PR"}
            </button>
          </form>

          {isLoading && <ExecutionTrace trace={liveTrace} isLoading={true} />}

          <ToolCards />
        </>
      )}

      {result && (
        <div className="results-container">
          <div className="results-topbar">
            <div>
              <span className="focus-tag">Focus: {result.focus}</span>
              <h2 className="pr-heading">{result.pr_title}</h2>
              <a
                href={result.pr_url}
                target="_blank"
                rel="noreferrer"
                className="pr-link"
              >
                {result.pr_url}
              </a>
            </div>
            <button type="button" className="btn-secondary" onClick={handleReset}>
              Review Another PR
            </button>
          </div>

          <ReviewSummary summary={result.summary} />
          <ExecutionTrace trace={result.trace} isLoading={false} />
          <FindingsDashboard findings={result.findings} />

          {result.agent_notes && (
            <section className="panel">
              <h2>Reviewer Summary Notes</h2>
              <p className="agent-notes">{result.agent_notes}</p>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
