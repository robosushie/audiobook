"""Admin platform settings routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.db import get_session
from src.lib.feature.speech_speed.service import list_speech_speeds, upsert_speech_speeds
from src.lib.schemas.speech_speed import SpeechSpeedBulkUpdate, SpeechSpeedListResponse
from src.models.settings.speech_speed import SpeechSpeedRead

TAG = "Settings"
router = APIRouter(prefix="/settings", tags=[TAG])


@router.get(
    "/speech-speeds",
    name="List speech speeds",
    response_model=SpeechSpeedListResponse,
)
async def get_speech_speeds(
    session: AsyncSession = Depends(get_session),
) -> SpeechSpeedListResponse:
    """Return speaking-rate settings for every catalogue language."""
    items = await list_speech_speeds(session)
    return SpeechSpeedListResponse(items=items)


@router.put(
    "/speech-speeds",
    name="Update speech speeds",
    response_model=SpeechSpeedListResponse,
)
async def put_speech_speeds(
    body: SpeechSpeedBulkUpdate,
    session: AsyncSession = Depends(get_session),
) -> SpeechSpeedListResponse:
    """Upsert speaking-rate settings used for all future audiobook generations."""
    items = await upsert_speech_speeds(
        session,
        [SpeechSpeedRead(language=item.language, speed=item.speed) for item in body.items],
    )
    await session.commit()
    return SpeechSpeedListResponse(items=items)
