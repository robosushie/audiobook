"""Per-language speech generation speed settings."""

from sqlalchemy import String
from sqlmodel import Field, SQLModel

from src.constants.cloner import (
    CLONE_SPEECH_SPEED,
    CLONE_SPEECH_SPEED_MAX,
    CLONE_SPEECH_SPEED_MIN,
)
from src.constants.model import ORM_METADATA
from src.enums.language import Language
from src.models.common import TimestampMixin


class SpeechSpeedBase(SQLModel):
    """Shared non-key fields for speech-speed schemas."""

    speed: float = Field(
        default=CLONE_SPEECH_SPEED,
        ge=CLONE_SPEECH_SPEED_MIN,
        le=CLONE_SPEECH_SPEED_MAX,
    )


class SpeechSpeedCreate(SpeechSpeedBase):
    """Payload to insert a language speech-speed row."""

    language: Language


class SpeechSpeedUpdate(SQLModel):
    """PATCH-style update for a language speech speed."""

    speed: float | None = Field(
        default=None,
        ge=CLONE_SPEECH_SPEED_MIN,
        le=CLONE_SPEECH_SPEED_MAX,
    )


class SpeechSpeedDelete(SQLModel):
    """Confirmation after deleting a speech-speed row."""

    language: Language
    deleted: bool = True


class SpeechSpeedRead(SpeechSpeedBase):
    """API response for one language speech speed."""

    language: Language


class SpeechSpeed(SpeechSpeedBase, TimestampMixin, table=True):
    """Persisted speaking-rate multiplier used for all clones in a language."""

    metadata = ORM_METADATA
    __tablename__ = "speech_speeds"

    language: Language = Field(sa_type=String(16), primary_key=True)
