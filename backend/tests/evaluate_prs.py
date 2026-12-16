"""
Run this evaluation script after pushing the 5 planted-bug PRs to your public GitHub repo.
Usage:
    python tests/evaluate_prs.py https://github.com/<your-username>/<your-repo>
"""
import json
import sys
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(BACKEND_DIR / ".env")

from agent import run_pr_review_agent  # noqa: E402


PLANTED_PRS = [
    {
        "pr_number": 1,
        "focus": "Security",
        "planted_bug": "SQL Injection via f-string query in app/database.py",
        "expected_file": "app/database.py",
        "keywords": ["sql", "injection", "parameter", "format", "f-string"],
    },
    {
        "pr_number": 2,
        "focus": "Bugs",
        "planted_bug": "Missing None/null check before accessing user profile in app/profile.py",
        "expected_file": "app/profile.py",
        "keywords": ["none", "null", "attribute", "check", "optional"],
    },
    {
        "pr_number": 3,
        "focus": "Style",
        "planted_bug": "Unused imports (os, sys, json) in app/helpers.py",
        "expected_file": "app/helpers.py",
        "keywords": ["unused", "import", "f401"],
    },
    {
        "pr_number": 4,
        "focus": "Bugs",
        "planted_bug": "Bare except swallowing exceptions silently in app/loader.py",
        "expected_file": "app/loader.py",
        "keywords": ["except", "bare", "exception", "swallow", "error", "e722"],
    },
    {
        "pr_number": 5,
        "focus": "Security",
        "planted_bug": "Command injection via subprocess with shell=True in app/exporter.py",
        "expected_file": "app/exporter.py",
        "keywords": ["command", "injection", "shell=true", "subprocess", "unsanitized"],
    },
]


def main():
    if len(sys.argv) < 2:
        print("Usage: python tests/evaluate_prs.py https://github.com/<owner>/<repo>")
        sys.exit(1)

    repo_url = sys.argv[1].rstrip("/")
    total_planted = len(PLANTED_PRS)
    caught = 0
    false_positives = 0
    results = []

    for item in PLANTED_PRS:
        pr_url = f"{repo_url}/pull/{item['pr_number']}"
        print(f"Reviewing {pr_url} (Focus: {item['focus']})...")
        review = run_pr_review_agent(pr_url=pr_url, focus=item["focus"], max_steps=6)

        matched = False
        for finding in review.findings:
            text = f"{finding.file} {finding.message} {finding.fix}".lower()
            if item["expected_file"].lower() in finding.file.lower() and any(
                kw in text for kw in item["keywords"]
            ):
                matched = True
            else:
                false_positives += 1

        if matched:
            caught += 1

        results.append(
            {
                "pr_url": pr_url,
                "planted_bug": item["planted_bug"],
                "detected": matched,
                "steps_completed": review.summary.steps_completed,
                "findings": [f.model_dump() for f in review.findings],
            }
        )

    detection_rate = round((caught / total_planted) * 100, 2)
    report = {
        "total_planted_bugs": total_planted,
        "bugs_successfully_detected": caught,
        "bugs_missed": total_planted - caught,
        "false_positives": false_positives,
        "detection_rate_percent": detection_rate,
        "individual_pr_results": results,
    }

    report_path = BACKEND_DIR / "evaluation_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== EVALUATION SUMMARY ===")
    print(json.dumps(report, indent=2))
    print(f"\nSaved report to {report_path}")


if __name__ == "__main__":
    main()
