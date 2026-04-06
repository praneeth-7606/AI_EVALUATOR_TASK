from typing import Literal

from pydantic import BaseModel, Field, field_validator


AllowedRole = Literal["user", "assistant", "system", "tool"]


class TranscriptMessage(BaseModel):
    role: AllowedRole
    content: str = Field(min_length=1)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message content cannot be empty.")
        return cleaned


class TranscriptInput(BaseModel):
    messages: list[TranscriptMessage] = Field(min_length=1)
    source: str = "unknown"
    session_id: str = "session"

    @field_validator("source", "session_id")
    @classmethod
    def normalize_identifier(cls, value: str) -> str:
        return value.strip() or "unknown"


class Interaction(BaseModel):
    step_index: int
    user_query: str
    assistant_response: str
    intent: str
    phase: str | None = None
    timestamp: int | None = None  # For timeline visualization


class ParsedTranscript(BaseModel):
    source: str
    session_id: str
    messages: list[TranscriptMessage]
    interactions: list[Interaction]


class TimelineEvent(BaseModel):
    """Timeline event for visualization."""
    step_index: int
    phase: str
    intent: str
    summary: str
    duration_estimate: int  # Estimated duration in seconds
    confidence: float  # Confidence in phase classification

