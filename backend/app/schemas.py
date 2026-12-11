from typing import Literal

from pydantic import BaseModel, Field


class GuideContext(BaseModel):
    guide_id: int
    step: int


class ChatRequest(BaseModel):
    session_id: str | None = None
    question: str
    guide_context: GuideContext | None = None


class FeedbackRequest(BaseModel):
    message_id: int
    nilai: Literal[1, -1]
    komentar: str | None = Field(default=None, max_length=500)
