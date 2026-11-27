"""API DTOs for per-language speech generation speed settings."""

from pydantic import BaseModel, Field

from src.constants.cloner import CLONE_SPEECH_SPEED_MAX, CLONE_SPEECH_SPEED_MIN
from src.enums.language import Language
from src.models.settings.speech_speed import SpeechSpeedRead


class SpeechSpeedItem(BaseModel):
    """One language → speaking-rate pair."""

    language: Language
    speed: float = Field(ge=CLONE_SPEECH_SPEED_MIN, le=CLONE_SPEECH_SPEED_MAX)


class SpeechSpeedListResponse(BaseModel):
    """All configured (or default) speech speeds."""

    items: list[SpeechSpeedRead]


class SpeechSpeedBulkUpdate(BaseModel):
    """Replace speeds for the provided languages."""

    items: list[SpeechSpeedItem] = Field(min_length=1)
