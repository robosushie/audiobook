"""Pydantic schemas for voice cloning and audiobook generation."""

from uuid import UUID

from pydantic import BaseModel, Field

from src.constants.cloner import (
    CLONE_SPEECH_SPEED,
    CLONE_SPEECH_SPEED_MAX,
    CLONE_SPEECH_SPEED_MIN,
)
from src.enums.cloner import ClonerType
from src.enums.language import Language


class CloneRequest(BaseModel):
    """Reference voice + manuscript text to synthesize."""

    reference_audio: bytes
    reference_text: str = Field(min_length=1)
    source_text: str = Field(min_length=1)
    language: Language
    speed: float = Field(
        default=CLONE_SPEECH_SPEED,
        ge=CLONE_SPEECH_SPEED_MIN,
        le=CLONE_SPEECH_SPEED_MAX,
        description="Speaking rate multiplier (<1 slower, >1 faster)",
    )


class CloneResult(BaseModel):
    """Synthesized audiobook audio."""

    audio_bytes: bytes
    duration: float = Field(ge=0.0)


class GenerateAudiobookRequest(BaseModel):
    """Inputs to generate a personalised audiobook from a book + voice profile."""

    voice_profile_id: UUID
    book_id: UUID
    user_id: UUID
    cloner_type: ClonerType | None = None
