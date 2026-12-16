import React from "react";

const TOOLS = [
  {
    name: "get_pr_diff",
    title: "PR Diff Extractor",
    description:
      "Parses the GitHub PR URL and fetches metadata, changed files, additions, deletions, and unified diff patches.",
  },
  {
    name: "get_file",
    title: "Full File Context",
    description:
      "Fetches complete file contents at the PR head commit when surrounding context beyond the patch is required.",
  },
  {
    name: "run_linter",
    title: "Ruff Static Linter",
    description:
      "Runs Ruff static analysis on changed Python files to catch syntax issues, unused imports, and rule violations safely.",
  },
  {
    name: "report_finding",
    title: "Structured Reporter",
    description:
      "Validates and records deduplicated findings with severity, file path, line number, explanation, and fix.",
  },
];

export default function ToolCards() {
  return (
    <section className="tools-section">
      <h2 className="section-heading">Available Agent Tools</h2>
      <div className="tools-grid">
        {TOOLS.map((tool) => (
          <div key={tool.name} className="tool-card">
            <code className="tool-badge">{tool.name}()</code>
            <h3>{tool.title}</h3>
            <p>{tool.description}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
