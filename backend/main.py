from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from agent import run_pr_review_agent
from github_service import parse_pr_url
from schemas import ReviewRequest, ReviewResponse

load_dotenv()

app = FastAPI(
    title="PR Review Agent API",
    description="AI-powered GitHub Pull Request review assistant using Gemini tool calling and Ruff.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok", "service": "pr-review-agent"}


@app.post("/api/review", response_model=ReviewResponse)
def review_pull_request(payload: ReviewRequest) -> ReviewResponse:
    try:
        parse_pr_url(payload.pr_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        return run_pr_review_agent(
            pr_url=payload.pr_url,
            focus=payload.focus,
            max_steps=payload.max_steps,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Review failed: {exc}") from exc
