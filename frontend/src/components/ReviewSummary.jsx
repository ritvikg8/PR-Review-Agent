import React from "react";

export default function ReviewSummary({ summary }) {
  if (!summary) return null;

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Review Summary</h2>
        <span className="status-pill">{summary.status.replace("_", " ")}</span>
      </div>

      <div className="summary-grid">
        <div className="stat-box">
          <span className="stat-value">{summary.total_findings}</span>
          <span className="stat-label">Total Findings</span>
        </div>
        <div className="stat-box stat-high">
          <span className="stat-value">{summary.high_severity}</span>
          <span className="stat-label">High Severity</span>
        </div>
        <div className="stat-box stat-medium">
          <span className="stat-value">{summary.medium_severity}</span>
          <span className="stat-label">Medium Severity</span>
        </div>
        <div className="stat-box stat-low">
          <span className="stat-value">{summary.low_severity}</span>
          <span className="stat-label">Low Severity</span>
        </div>
        <div className="stat-box">
          <span className="stat-value">{summary.steps_completed} / 6</span>
          <span className="stat-label">Steps Completed</span>
        </div>
      </div>
    </section>
  );
}
