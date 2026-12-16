import base64
import os
import re
from typing import Any, Dict, List, Tuple
import httpx

GITHUB_PR_PATTERN = re.compile(
    r"^https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/pull/(\d+)(?:/.*)?$"
)


def parse_pr_url(pr_url: str) -> Tuple[str, str, int]:
    """Validate and extract (owner, repo, pr_number) from a GitHub PR URL."""
    cleaned = pr_url.strip()
    match = GITHUB_PR_PATTERN.match(cleaned)
    if not match:
        raise ValueError(
            "Invalid GitHub Pull Request URL. Expected format: https://github.com/<owner>/<repo>/pull/<number>"
        )
    owner, repo, pr_number_str = match.groups()
    return owner, repo, int(pr_number_str)


def _get_headers() -> Dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "PR-Review-Agent-Student-Project",
    }
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_pr_data(pr_url: str) -> Dict[str, Any]:
    """Fetch PR metadata and changed files with unified diff patches."""
    owner, repo, pr_number = parse_pr_url(pr_url)
    base_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"

    with httpx.Client(timeout=20.0, headers=_get_headers()) as client:
        pr_resp = client.get(base_url)
        if pr_resp.status_code == 404:
            raise ValueError(f"Pull Request #{pr_number} not found in {owner}/{repo} (or repository is private).")
        if pr_resp.status_code == 403:
            raise RuntimeError("GitHub API rate limit exceeded or access forbidden. Add GITHUB_TOKEN in .env.")
        pr_resp.raise_for_status()
        pr_json = pr_resp.json()

        files_resp = client.get(f"{base_url}/files", params={"per_page": 100})
        files_resp.raise_for_status()
        files_json = files_resp.json()

    head_sha = pr_json["head"]["sha"]
    changed_files: List[Dict[str, Any]] = []
    for f in files_json:
        changed_files.append(
            {
                "filename": f.get("filename"),
                "status": f.get("status"),
                "additions": f.get("additions", 0),
                "deletions": f.get("deletions", 0),
                "patch": f.get("patch", "[No text patch available - binary or huge file]"),
            }
        )

    return {
        "owner": owner,
        "repo": repo,
        "pr_number": pr_number,
        "title": pr_json.get("title", ""),
        "state": pr_json.get("state", ""),
        "head_sha": head_sha,
        "base_ref": pr_json["base"]["ref"],
        "head_ref": pr_json["head"]["ref"],
        "changed_files": changed_files,
    }


def fetch_file_at_ref(owner: str, repo: str, path: str, ref: str) -> str:
    """Fetch complete file text at a specific commit SHA from GitHub."""
    normalized = path.lstrip("/")
    if ".." in normalized.split("/"):
        raise ValueError("Invalid file path.")

    url = f"https://api.github.com/repos/{owner}/{repo}/contents/{normalized}"
    with httpx.Client(timeout=20.0, headers=_get_headers()) as client:
        resp = client.get(url, params={"ref": ref})
        if resp.status_code == 404:
            raise FileNotFoundError(f"File '{path}' not found at commit {ref[:7]}.")
        if resp.status_code == 403:
            raise RuntimeError("GitHub API rate limit exceeded or access forbidden.")
        resp.raise_for_status()
        data = resp.json()

    if isinstance(data, list):
        raise ValueError(f"Path '{path}' is a directory, not a file.")

    if data.get("encoding") != "base64" or "content" not in data:
        raise ValueError(f"File '{path}' is binary or unsupported for text inspection.")

    try:
        raw_bytes = base64.b64decode(data["content"])
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"File '{path}' is not valid UTF-8 text (likely binary).") from exc
