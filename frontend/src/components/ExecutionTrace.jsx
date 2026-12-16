import React from "react";

export default function ExecutionTrace({ trace, isLoading }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Agent Execution Trace</h2>
        <span className="pill">{trace.length} step(s)</span>
      </div>

      {isLoading && trace.length === 0 ? (
        <div className="trace-loading">
          <div className="spinner" />
          <p>Agent is inspecting the Pull Request and calling tools...</p>
        </div>
      ) : trace.length === 0 ? (
        <p className="muted-text">No tool steps recorded.</p>
      ) : (
        <ol className="trace-list">
          {trace.map((item) => (
            <li key={item.step} className="trace-item">
              <div className="trace-top">
                <span className="step-badge">Step {item.step}</span>
                <code className="trace-tool">{item.tool_name}</code>
                <span
                  className={`status-badge ${
                    item.status === "success" ? "status-ok" : "status-err"
                  }`}
                >
                  {item.status}
                </span>
              </div>
              <p className="trace-desc">{item.description}</p>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
