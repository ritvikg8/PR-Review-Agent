import React from "react";

export default function FindingsDashboard({ findings }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Findings Dashboard</h2>
        <span className="pill">{findings.length} issue(s)</span>
      </div>

      {findings.length === 0 ? (
        <div className="empty-state">
          <h3>No Issues Detected</h3>
          <p>
            The agent inspected the pull request and found no verified bugs,
            vulnerabilities, or rule violations for the selected focus.
          </p>
        </div>
      ) : (
        <div className="findings-list">
          {findings.map((finding, idx) => (
            <article key={`${finding.file}-${finding.line}-${idx}`} className="finding-card">
              <div className="finding-header">
                <span className={`severity-badge sev-${finding.severity.toLowerCase()}`}>
                  {finding.severity}
                </span>
                <code className="finding-location">
                  {finding.file} : Line {finding.line}
                </code>
              </div>

              <div className="finding-body">
                <p className="finding-message">{finding.message}</p>
                <div className="finding-fix">
                  <strong>Suggested Fix:</strong>
                  <pre>{finding.fix}</pre>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
