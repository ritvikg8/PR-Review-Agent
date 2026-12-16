from contextvars import ContextVar
from dataclasses import dataclass, field
import json
import os
import subprocess
import tempfile
from typing import Any, Callable, Dict, List, Optional, Tuple
from pydantic import ValidationError

from github_service import fetch_file_at_ref, fetch_pr_data
from schemas import Finding, ReviewFocus, SeverityLevel, TraceStep


@dataclass
class ReviewSession:
    """Holds per-review state so concurrent requests never overwrite each other."""

    pr_url: str
    focus: ReviewFocus
    max_steps: int = 6
    step_count: int = 0
    owner: Optional[str] = None
    repo: Optional[str] = None
    pr_number: Optional[int] = None
    head_sha: Optional[str] = None
    changed_files: List[Dict[str, Any]] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)
    trace: List[TraceStep] = field(default_factory=list)
    seen_calls: set[str] = field(default_factory=set)
    _seen_finding_keys: set[Tuple[str, str, int, str]] = field(default_factory=set)

    def record_trace(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        status: str,
        description: str,
    ) -> None:
        self.step_count += 1
        self.trace.append(
            TraceStep(
                step=self.step_count,
                tool_name=tool_name,
                arguments=arguments,
                status="error" if status == "error" else "success",
                description=description,
            )
        )

    def add_finding(self, finding: Finding) -> bool:
        """Returns True if added, False if duplicate."""
        key = (
            finding.severity,
            finding.file.strip(),
            finding.line,
            finding.message.strip().lower(),
        )
        if key in self._seen_finding_keys:
            return False
        self._seen_finding_keys.add(key)
        self.findings.append(finding)
        return True


_current_session: ContextVar[Optional[ReviewSession]] = ContextVar(
    "current_review_session", default=None
)


def set_active_session(session: Optional[ReviewSession]) -> None:
    _current_session.set(session)


def get_active_session() -> ReviewSession:
    session = _current_session.get()
    if session is None:
        session = ReviewSession(pr_url="", focus="Bugs", max_steps=6)
        _current_session.set(session)
    return session


def get_pr_diff(pr_url: str) -> Dict[str, Any]:
    """Fetch PR metadata, changed files, and unified diffs from GitHub."""
    session = get_active_session()
    try:
        data = fetch_pr_data(pr_url)
        session.pr_url = pr_url
        session.owner = data["owner"]
        session.repo = data["repo"]
        session.pr_number = data["pr_number"]
        session.head_sha = data["head_sha"]
        session.changed_files = data["changed_files"]

        summary_files = [
            {
                "filename": f["filename"],
                "status": f["status"],
                "additions": f["additions"],
                "deletions": f["deletions"],
                "patch": f["patch"][:4000],
            }
            for f in data["changed_files"]
        ]
        return {
            "ok": True,
            "pr_number": data["pr_number"],
            "title": data["title"],
            "state": data["state"],
            "base_ref": data["base_ref"],
            "head_ref": data["head_ref"],
            "changed_files_count": len(summary_files),
            "files": summary_files,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def get_file(path: str) -> Dict[str, Any]:
    """Retrieve complete contents of a changed file from the PR head commit."""
    session = get_active_session()
    if not session.owner or not session.repo or not session.head_sha:
        return {
            "ok": False,
            "error": "No PR context loaded yet. Call get_pr_diff first.",
        }

    changed_names = {f["filename"] for f in session.changed_files}
    if changed_names and path not in changed_names:
        return {
            "ok": False,
            "error": f"File '{path}' is not in the PR's changed files list.",
        }

    try:
        content = fetch_file_at_ref(
            owner=session.owner,
            repo=session.repo,
            path=path,
            ref=session.head_sha,
        )
        lines = content.splitlines()
        numbered = "\n".join(f"{idx + 1}: {line}" for idx, line in enumerate(lines))
        return {
            "ok": True,
            "path": path,
            "line_count": len(lines),
            "content": numbered[:12000],
            "truncated": len(numbered) > 12000,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def run_linter(path: str) -> Dict[str, Any]:
    """Run Ruff static analysis on a supported Python file without executing code."""
    if not path.endswith(".py"):
        return {
            "ok": False,
            "error": f"Ruff only supports .py files. Cannot lint '{path}'.",
        }

    session = get_active_session()
    source_code: Optional[str] = None

    if session.owner and session.repo and session.head_sha:
        try:
            source_code = fetch_file_at_ref(
                owner=session.owner,
                repo=session.repo,
                path=path,
                ref=session.head_sha,
            )
        except Exception as exc:
            return {"ok": False, "error": f"Unable to fetch '{path}' for linting: {exc}"}
    elif os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                source_code = handle.read()
        except Exception as exc:
            return {"ok": False, "error": f"Unable to read local file '{path}': {exc}"}
    else:
        return {
            "ok": False,
            "error": f"File '{path}' is not available in PR session or local disk.",
        }

    tmp_path: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", encoding="utf-8", delete=False
        ) as tmp:
            tmp.write(source_code)
            tmp_path = tmp.name

        completed = subprocess.run(
            ["ruff", "check", "--output-format", "json", tmp_path],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

        if completed.returncode not in (0, 1):
            err_msg = completed.stderr.strip() or "Ruff execution failed."
            return {"ok": False, "error": err_msg}

        raw_issues = json.loads(completed.stdout or "[]")
        issues = [
            {
                "code": item.get("code"),
                "message": item.get("message"),
                "line": item.get("location", {}).get("row", 1),
                "column": item.get("location", {}).get("column", 1),
            }
            for item in raw_issues
        ]
        return {
            "ok": True,
            "path": path,
            "issue_count": len(issues),
            "issues": issues,
        }
    except FileNotFoundError:
        return {"ok": False, "error": "Ruff binary is not installed in the Python environment."}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Ruff timed out while linting the file."}
    except json.JSONDecodeError as exc:
        return {"ok": False, "error": f"Failed to parse Ruff output: {exc}"}
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def report_finding(
    severity: SeverityLevel,
    file: str,
    line: int,
    message: str,
    fix: str,
) -> Dict[str, Any]:
    """Validate and record a structured code review finding."""
    session = get_active_session()
    try:
        finding = Finding(
            severity=severity,
            file=file,
            line=line,
            message=message,
            fix=fix,
        )
    except ValidationError as exc:
        return {
            "ok": False,
            "error": f"Invalid finding fields: {exc.errors()[0]['msg']}",
        }

    added = session.add_finding(finding)
    if not added:
        return {
            "ok": True,
            "recorded": False,
            "reason": "Duplicate finding ignored.",
            "total_findings": len(session.findings),
        }

    return {
        "ok": True,
        "recorded": True,
        "total_findings": len(session.findings),
        "finding": finding.model_dump(),
    }


TOOL_FUNCTIONS: Dict[str, Callable[..., Dict[str, Any]]] = {
    "get_pr_diff": get_pr_diff,
    "get_file": get_file,
    "run_linter": run_linter,
    "report_finding": report_finding,
}

GEMINI_TOOL_DECLARATIONS: List[Dict[str, Any]] = [
    {
        "name": "get_pr_diff",
        "description": (
            "Fetch pull request metadata, changed file list, and unified diff patches "
            "from a public GitHub Pull Request URL."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "pr_url": {
                    "type": "STRING",
                    "description": "Full GitHub PR URL, e.g., https://github.com/owner/repo/pull/1",
                }
            },
            "required": ["pr_url"],
        },
    },
    {
        "name": "get_file",
        "description": (
            "Retrieve full contents of a changed file at the PR head commit to inspect "
            "surrounding context beyond the diff patch."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "path": {
                    "type": "STRING",
                    "description": "Repository-relative path of a changed file in the PR.",
                }
            },
            "required": ["path"],
        },
    },
    {
        "name": "run_linter",
        "description": (
            "Run Ruff static code analysis on a changed Python (.py) file without executing code."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "path": {
                    "type": "STRING",
                    "description": "Repository-relative path of the Python file to lint.",
                }
            },
            "required": ["path"],
        },
    },
    {
        "name": "report_finding",
        "description": (
            "Record a verified code review finding with severity, file path, line number, "
            "clear problem explanation, and actionable suggested fix."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "severity": {
                    "type": "STRING",
                    "enum": ["High", "Medium", "Low"],
                    "description": "Issue severity level: High, Medium, or Low.",
                },
                "file": {
                    "type": "STRING",
                    "description": "File path where the issue occurs.",
                },
                "line": {
                    "type": "INTEGER",
                    "description": "1-based line number of the issue.",
                },
                "message": {
                    "type": "STRING",
                    "description": "Evidence-backed explanation of the bug, vulnerability, or style issue.",
                },
                "fix": {
                    "type": "STRING",
                    "description": "Concrete recommended code fix.",
                },
            },
            "required": ["severity", "file", "line", "message", "fix"],
        },
    },
]
