from pathlib import Path
import sys
from unittest.mock import MagicMock, patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from agent import run_pr_review_agent


def _make_fc_response(name: str, args: dict):
    fc = MagicMock()
    fc.name = name
    fc.args = args

    part = MagicMock()
    part.function_call = fc
    part.text = None

    content = MagicMock()
    content.parts = [part]

    candidate = MagicMock()
    candidate.content = content

    resp = MagicMock()
    resp.candidates = [candidate]
    resp.text = None
    return resp


def _make_text_response(text: str):
    part = MagicMock()
    part.function_call = None
    part.text = text

    content = MagicMock()
    content.parts = [part]

    candidate = MagicMock()
    candidate.content = content

    resp = MagicMock()
    resp.candidates = [candidate]
    resp.text = text
    return resp


@patch.dict("os.environ", {"GEMINI_API_KEY": "test-dummy-key"})
@patch("agent.genai.Client")
@patch("tools.fetch_pr_data")
def test_agent_executes_tool_calls_and_enforces_max_steps(mock_fetch_pr, mock_client_cls):
    mock_fetch_pr.return_value = {
        "owner": "demo",
        "repo": "repo",
        "pr_number": 1,
        "title": "Add login query",
        "state": "open",
        "head_sha": "abc1234",
        "base_ref": "main",
        "head_ref": "feat/login",
        "changed_files": [
            {
                "filename": "db.py",
                "status": "added",
                "additions": 5,
                "deletions": 0,
                "patch": "+ query = f'SELECT * FROM users WHERE id={user_id}'",
            }
        ],
    }

    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.models.generate_content.side_effect = [
        _make_fc_response("get_pr_diff", {"pr_url": "https://github.com/demo/repo/pull/1"}),
        _make_fc_response(
            "report_finding",
            {
                "severity": "High",
                "file": "db.py",
                "line": 1,
                "message": "SQL injection risk via f-string interpolation.",
                "fix": "Use parameterized SQL queries.",
            },
        ),
        _make_text_response("Review complete. Found 1 high-severity SQL injection issue."),
    ]

    result = run_pr_review_agent(
        pr_url="https://github.com/demo/repo/pull/1",
        focus="Security",
        max_steps=6,
    )

    assert result.summary.total_findings == 1
    assert result.summary.high_severity == 1
    assert result.summary.steps_completed == 2
    assert result.findings[0].file == "db.py"


@patch.dict("os.environ", {"GEMINI_API_KEY": "test-dummy-key"})
@patch("agent.genai.Client")
def test_agent_caps_steps_at_six(mock_client_cls):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    # Simulate a loop trying to call tools more than 6 times
    mock_client.models.generate_content.return_value = _make_fc_response(
        "get_pr_diff", {"pr_url": "invalid-url"}
    )

    result = run_pr_review_agent(
        pr_url="invalid-url",
        focus="Bugs",
        max_steps=10,  # Should be capped at 6
    )

    assert result.summary.steps_completed <= 6
    assert result.summary.status == "max_steps_reached"
