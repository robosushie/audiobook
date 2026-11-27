"""Load and update per-language speech generation speeds."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.constants.cloner import CLONE_SPEECH_SPEED
from src.constants.language import LANGUAGE_SETTINGS
from src.enums.language import Language
from src.models.settings.speech_speed import SpeechSpeed, SpeechSpeedRead


def default_speech_speed(_language: Language) -> float:
    """Fallback speaking rate when no DB row exists."""
    return CLONE_SPEECH_SPEED


async def get_speech_speed(session: AsyncSession, language: Language) -> float:
    """Return the configured speed for ``language``, or the global default."""
    result = await session.execute(
        select(SpeechSpeed.speed).where(SpeechSpeed.language == language),
    )
    value = result.scalar_one_or_none()
    if value is None:
        return default_speech_speed(language)
    return float(value)


async def list_speech_speeds(session: AsyncSession) -> list[SpeechSpeedRead]:
    """Return speeds for every catalogue language (DB value or default)."""
    result = await session.execute(select(SpeechSpeed))
    by_language = {row.language: float(row.speed) for row in result.scalars().all()}
    return [
        SpeechSpeedRead(
            language=language,
            speed=by_language.get(language, default_speech_speed(language)),
        )
        for language in LANGUAGE_SETTINGS
    ]


async def upsert_speech_speeds(
    session: AsyncSession,
    speeds: list[SpeechSpeedRead],
) -> list[SpeechSpeedRead]:
    """Create or update speech speeds for the given languages."""
    for item in speeds:
        existing = await session.get(SpeechSpeed, item.language)
        if existing is None:
            session.add(SpeechSpeed(language=item.language, speed=item.speed))
        else:
            existing.speed = item.speed
    await session.flush()
    return await list_speech_speeds(session)
