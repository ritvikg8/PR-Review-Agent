"""
Helper script to generate a clean base repo and 5 feature branches with intentionally planted bugs
so you can push them to a public GitHub repository and open 5 Pull Requests.

Usage:
    python scripts/setup_test_prs.py ./pr-review-test-repo <your-github-repo-git-url>
Example:
    python scripts/setup_test_prs.py ./pr-review-test-repo https://github.com/youruser/pr-review-demo.git
"""
import os
import subprocess
import sys
from pathlib import Path


def run(cmd, cwd):
    print(f"$ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)


def write_file(repo_dir: Path, rel_path: str, content: str):
    target = repo_dir / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def main():
    if len(sys.argv) < 3:
        print("Usage: python scripts/setup_test_prs.py <local_folder> <remote_git_url>")
        sys.exit(1)

    repo_dir = Path(sys.argv[1]).resolve()
    remote_url = sys.argv[2]

    if repo_dir.exists():
        print(f"Error: Directory {repo_dir} already exists. Choose a new folder name.")
        sys.exit(1)

    repo_dir.mkdir(parents=True)
    run(["git", "init", "-b", "main"], cwd=repo_dir)
    run(["git", "config", "user.name", "Skill Lab Student"], cwd=repo_dir)
    run(["git", "config", "user.email", "student@example.com"], cwd=repo_dir)

    # Clean base files on main
    write_file(
        repo_dir,
        "README.md",
        "# PR Review Agent Demo Repository\n\nClean base branch for testing automated PR reviews.\n",
    )
    write_file(repo_dir, "app/__init__.py", "")
    write_file(
        repo_dir,
        "app/database.py",
        "import sqlite3\n\ndef get_connection():\n    return sqlite3.connect(':memory:')\n",
    )
    write_file(
        repo_dir,
        "app/profile.py",
        "def format_username(user: dict) -> str:\n    return user.get('name', 'Guest').strip()\n",
    )
    write_file(
        repo_dir,
        "app/helpers.py",
        "def add_numbers(a: int, b: int) -> int:\n    return a + b\n",
    )
    write_file(
        repo_dir,
        "app/loader.py",
        "import json\n\ndef parse_payload(raw: str) -> dict:\n    return json.loads(raw)\n",
    )
    write_file(
        repo_dir,
        "app/exporter.py",
        "def build_filename(prefix: str) -> str:\n    return f'{prefix}_export.csv'\n",
    )

    run(["git", "add", "."], cwd=repo_dir)
    run(["git", "commit", "-m", "Initial clean base codebase"], cwd=repo_dir)
    run(["git", "remote", "add", "origin", remote_url], cwd=repo_dir)
    run(["git", "push", "-u", "origin", "main"], cwd=repo_dir)

    branches = [
        (
            "pr-1-sql-injection",
            "app/database.py",
            "import sqlite3\n\ndef get_connection():\n    return sqlite3.connect(':memory:')\n\n"
            "def find_user_by_email(conn, email: str):\n"
            "    cursor = conn.cursor()\n"
            "    query = f"SELECT id, email FROM users WHERE email = '{email}'"\n"
            "    cursor.execute(query)\n"
            "    return cursor.fetchone()\n",
            "Add user email lookup query",
        ),
        (
            "pr-2-missing-null-check",
            "app/profile.py",
            "def format_username(user: dict) -> str:\n    return user.get('name', 'Guest').strip()\n\n"
            "def get_email_domain(user: dict | None) -> str:\n"
            "    # Bug: user can be None and user.get('email') can be None\n"
            "    email = user.get('email')\n"
            "    return email.split('@')[1]\n",
            "Add email domain helper",
        ),
        (
            "pr-3-unused-imports",
            "app/helpers.py",
            "import os\nimport sys\nimport json\n\n"
            "def add_numbers(a: int, b: int) -> int:\n    return a + b\n",
            "Update helper utilities",
        ),
        (
            "pr-4-improper-error-handling",
            "app/loader.py",
            "import json\n\ndef parse_payload(raw: str) -> dict:\n    return json.loads(raw)\n\n"
            "def load_config_safe(path: str) -> dict:\n"
            "    try:\n"
            "        with open(path, 'r', encoding='utf-8') as f:\n"
            "            return json.load(f)\n"
            "    except:\n"
            "        return {}\n",
            "Add config loader helper",
        ),
        (
            "pr-5-command-injection",
            "app/exporter.py",
            "import subprocess\n\ndef build_filename(prefix: str) -> str:\n    return f'{prefix}_export.csv'\n\n"
            "def compress_export(user_filename: str) -> None:\n"
            "    subprocess.run(f'tar -czf archive.tar.gz {user_filename}', shell=True, check=True)\n",
            "Add archive compression helper",
        ),
    ]

    for branch_name, file_path, code, commit_msg in branches:
        run(["git", "checkout", "main"], cwd=repo_dir)
        run(["git", "checkout", "-b", branch_name], cwd=repo_dir)
        write_file(repo_dir, file_path, code)
        run(["git", "add", file_path], cwd=repo_dir)
        run(["git", "commit", "-m", commit_msg], cwd=repo_dir)
        run(["git", "push", "-u", "origin", branch_name], cwd=repo_dir)

    run(["git", "checkout", "main"], cwd=repo_dir)
    print("\nAll 5 branches pushed! Open Pull Requests #1 to #5 on GitHub against 'main'.")


if __name__ == "__main__":
    main()
