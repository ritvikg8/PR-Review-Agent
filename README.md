# PR Review Agent — AI-Powered GitHub Pull Request Reviewer

## 1. Project Introduction
**PR Review Agent** is a full-stack AI code review assistant built with **FastAPI**, **React + Vite**, **Google Gemini API (`google-genai`)**, and **Ruff**. Given any public GitHub Pull Request URL and a review focus (`Bugs`, `Security`, or `Style`), the agent autonomously inspects diffs, fetches full file context, runs static linting, and reports structured, evidence-backed findings for a human reviewer—without ever modifying repository code or posting comments to GitHub.

## 2. Problem Statement & Objectives
Manual code reviews are time-consuming and prone to overlooking subtle security flaws, missing null checks, or static lint errors. This project builds a safe, read-only AI review agent that:
1. Extracts PR diffs via the GitHub REST API.
2. Fetches full file contents when patch diffs lack surrounding context.
3. Runs Ruff static analysis on changed Python files without executing untrusted code.
4. Uses real Gemini tool/function calling (strictly capped at 6 steps) to generate validated findings (`High`, `Medium`, `Low`) with line numbers and actionable fixes.

## 3. Technology Stack
- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, HTTPX
- **AI Engine:** Google Gemini (`gemini-2.5-flash`) via official `google-genai` SDK
- **Static Linter:** Ruff (`ruff check --output-format json`)
- **Frontend:** React 18, Vite, responsive custom CSS
- **Testing:** Pytest + automated 5-PR evaluation harness

## 4. System Architecture
```text
[React + Vite Frontend]
       │  POST /api/review (pr_url, focus, max_steps)
       ▼
[FastAPI Backend (backend/main.py)]
       │  Creates isolated ReviewSession
       ▼
[Gemini Agent Loop (backend/agent.py)] ◄── Enforces max <= 6 steps & records Trace
       │
       ├──► Tool 1: get_pr_diff(pr_url)   ──► GitHub REST API (Metadata + Unified Diffs)
       ├──► Tool 2: get_file(path)        ──► GitHub REST API (Full file at head SHA)
       ├──► Tool 3: run_linter(path)      ──► Temp file + Ruff CLI (Static AST check)
       └──► Tool 4: report_finding(...)   ──► Pydantic validation + Deduplication
```

## 5. Four Independent Python Tools (`backend/tools.py`)
1. **`get_pr_diff(pr_url)`**: Validates the GitHub PR URL, extracts `owner`, `repo`, and `pr_number`, and retrieves metadata and unified diff patches.
2. **`get_file(path)`**: Downloads the complete file contents at the PR's head commit SHA so Gemini can inspect context outside the diff hunk.
3. **`run_linter(path)`**: Writes the changed Python file to a temporary file and runs `ruff check` statically without executing any repository code.
4. **`report_finding(severity, file, line, message, fix)`**: Validates inputs with Pydantic (`High` / `Medium` / `Low`) and ignores duplicate findings.

## 6. Agent Workflow & Security Guardrails
- **Step 1:** Calls `get_pr_diff` to inspect changed files.
- **Step 2:** Calls `get_file` and/or `run_linter` on relevant changed files.
- **Step 3:** Calls `report_finding` only when concrete evidence exists.
- **Security Controls:**
  - Never hardcodes API keys (loaded via `.env`).
  - Read-only GitHub integration (cannot push commits or comment).
  - Never executes untrusted PR code.
  - Treats all PR text, comments, and code as untrusted data.
  - Hard cap of **6 steps** per review.

## 7. Local Setup & Running Instructions

### Backend Setup
```bash
cd backend
cp .env.example .env
# Edit backend/.env and add your GEMINI_API_KEY
python -m venv .venv
# Activate virtual environment:
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

## 8. Testing & Evaluation Methodology
1. **Unit & Agent Tests:**
   ```bash
   cd backend
   python -m pytest -m "not network" -v
   ```
2. **GitHub 5-PR Benchmark:**
   - Create an empty public GitHub repository.
   - Run `python scripts/setup_test_prs.py ./demo-repo https://github.com/<user>/<repo>.git` to push `main` and 5 planted-bug branches (`pr-1-sql-injection`, `pr-2-missing-null-check`, `pr-3-unused-imports`, `pr-4-improper-error-handling`, `pr-5-command-injection`).
   - Open Pull Requests #1 through #5 on GitHub.
   - Run `python backend/tests/evaluate_prs.py https://github.com/<user>/<repo>` to generate `backend/evaluation_report.json` with exact Detection Rate and False Positive counts.

## 9. Screenshots
*(Add screenshots of your Input Screen, Execution Trace, Findings Dashboard, and Review Summary here after running your local evaluation.)*

## 10. Deployment Instructions
### Backend (Render / Railway)
1. Push this repository to GitHub.
2. Create a new **Web Service** pointing to the `backend` root directory.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables `GEMINI_API_KEY` (and optional `GITHUB_TOKEN`).

### Frontend (Vercel / Netlify)
1. Import the same GitHub repository into Vercel or Netlify with root directory `frontend`.
2. Build command: `npm run build`, Output directory: `dist`.
3. Add environment variable `VITE_API_BASE_URL` pointing to your deployed backend URL (e.g., `https://pr-review-api.onrender.com`).
