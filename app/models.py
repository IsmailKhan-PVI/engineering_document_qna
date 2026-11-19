from pydantic import BaseModel, Field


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
