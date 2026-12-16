from pathlib import Path
import sys
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from tools import ReviewSession, get_file, get_pr_diff, report_finding, run_linter, set_active_session


def test_get_pr_diff_invalid_url():
    session = ReviewSession(pr_url="not-a-valid-url", focus="Bugs", max_steps=6)
    set_active_session(session)
    try:
        result = get_pr_diff("not-a-valid-url")
        assert result["ok"] is False
        assert "Invalid GitHub Pull Request URL" in result["error"]
    finally:
        set_active_session(None)


def test_get_file_without_pr_context():
    session = ReviewSession(pr_url="", focus="Bugs", max_steps=6)
    set_active_session(session)
    try:
        result = get_file("app.py")
        assert result["ok"] is False
        assert "No PR context loaded" in result["error"]
    finally:
        set_active_session(None)


def test_run_linter_on_local_python_file(tmp_path: Path):
    bad_file = tmp_path / "sample_bad.py"
    bad_file.write_text("import os\nimport sys\n\nx = 1\n", encoding="utf-8")

    session = ReviewSession(pr_url="", focus="Style", max_steps=6)
    set_active_session(session)
    try:
        result = run_linter(str(bad_file))
        assert result["ok"] is True
        assert result["issue_count"] >= 2
        codes = {issue["code"] for issue in result["issues"]}
        assert "F401" in codes
    finally:
        set_active_session(None)


def test_run_linter_rejects_non_python_file(tmp_path: Path):
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("hello world\n", encoding="utf-8")

    session = ReviewSession(pr_url="", focus="Style", max_steps=6)
    set_active_session(session)
    try:
        result = run_linter(str(txt_file))
        assert result["ok"] is False
        assert ".py" in result["error"]
    finally:
        set_active_session(None)


def test_report_finding_validation_and_deduplication():
    session = ReviewSession(pr_url="", focus="Bugs", max_steps=6)
    set_active_session(session)
    try:
        first = report_finding(
            severity="High",
            file="auth.py",
            line=12,
            message="SQL query uses string formatting with untrusted user input.",
            fix="Use parameterized query placeholders instead of f-strings.",
        )
        assert first["ok"] is True
        assert first["recorded"] is True
        assert len(session.findings) == 1

        duplicate = report_finding(
            severity="High",
            file="auth.py",
            line=12,
            message="SQL query uses string formatting with untrusted user input.",
            fix="Use parameterized query placeholders instead of f-strings.",
        )
        assert duplicate["ok"] is True
        assert duplicate["recorded"] is False
        assert len(session.findings) == 1

        invalid = report_finding(
            severity="Critical",
            file="auth.py",
            line=12,
            message="Bad severity",
            fix="Fix severity",
        )
        assert invalid["ok"] is False
    finally:
        set_active_session(None)


@pytest.mark.network
def test_get_pr_diff_real_public_pr():
    """Optional live GitHub check against a real public PR (octocat/Hello-World)."""
    session = ReviewSession(
        pr_url="https://github.com/octocat/Hello-World/pull/1",
        focus="Bugs",
        max_steps=6,
    )
    set_active_session(session)
    try:
        result = get_pr_diff("https://github.com/octocat/Hello-World/pull/1")
        assert isinstance(result["ok"], bool)
    finally:
        set_active_session(None)
