from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


ReviewFocus = Literal["Bugs", "Security", "Style"]
SeverityLevel = Literal["High", "Medium", "Low"]


class Finding(BaseModel):
    severity: SeverityLevel = Field(..., description="Must be High, Medium, or Low")
    file: str = Field(..., min_length=1, description="Relative file path in repository")
    line: int = Field(..., ge=1, description="1-indexed line number where issue occurs")
    message: str = Field(..., min_length=5, description="Clear explanation of the problem")
    fix: str = Field(..., min_length=5, description="Actionable suggested fix")

    @field_validator("file", "message", "fix")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned


class TraceStep(BaseModel):
    step: int = Field(..., ge=1)
    tool_name: str
    arguments: dict
    status: Literal["success", "error"]
    description: str


class ReviewRequest(BaseModel):
    pr_url: str = Field(..., description="Public GitHub Pull Request URL")
    focus: ReviewFocus = Field(default="Bugs")
    max_steps: int = Field(default=6, ge=1, le=6)


class ReviewSummary(BaseModel):
    total_findings: int
    high_severity: int
    medium_severity: int
    low_severity: int
    steps_completed: int
    status: Literal["completed", "max_steps_reached", "error"]


class ReviewResponse(BaseModel):
    pr_url: str
    pr_title: str
    focus: ReviewFocus
    trace: List[TraceStep]
    findings: List[Finding]
    summary: ReviewSummary
    agent_notes: Optional[str] = None
