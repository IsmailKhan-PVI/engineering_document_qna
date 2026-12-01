from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class Box(BaseModel):
    page: int
    l: float
    t: float
    r: float
    b: float


class Source(BaseModel):
    document: str
    page: int | None = None
    headings: list[str] = []
    boxes: list[Box] = []
    score: float
    vector_score: float | None = None
    text: str


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


class IngestResponse(BaseModel):
    document: str
    chunks: int
    reused: bool = False
    message: str


class UploadJobResponse(BaseModel):
    """Response for async upload request."""
    job_id: str
    status: str
    message: str


class JobStatusResponse(BaseModel):
    """Response for job status query."""
    job_id: str
    status: str
    job_type: str
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[IngestResponse] = None
    error: Optional[str] = None


class JobCancelResponse(BaseModel):
    """Response for job cancellation."""
    job_id: str
    cancelled: bool
    message: str
