"""Stateless voice-cloning HTTP service (Chatterbox, IndicF5, Habibi)."""

import asyncio
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from src.constants.cloner import (
    CLONE_SPEECH_SPEED,
    CLONE_SPEECH_SPEED_MAX,
    CLONE_SPEECH_SPEED_MIN,
)
from src.enums.cloner import ClonerType
from src.enums.language import Language
from src.lib.cloner.assets import ensure_cloner_assets_downloaded
from src.lib.cloner.factory import clone_speech, resolve_cloner_type
from src.lib.fastapi.routes.health import router as health_router
from src.lib.schemas.cloner import CloneRequest, CloneResult
from src.lib.schemas.fastapi import Middleware
from src.lib.schemas.fastapi import Server as FastAPIServer

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(name)s: %(message)s",
    force=True,
)

logger = logging.getLogger(__name__)

# One synthesis at a time. The API retries after an hour, and the first thread
# keeps running after that client gives up. A second IndicF5 pass on the same
# 6GB GPU stalls both of them.
_CLONE_LOCK = threading.Lock()

_server = FastAPIServer(
    title="Audiobook Cloner",
    description="Stateless voice cloning: English and Hindi Chatterbox, Arabic Habibi",
    version="1.0.0",
    base_path="/api",
    enable_docs=True,
)
_middleware = Middleware(
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Download cloner weights once, then serve clone requests."""
    logger.info("Ensuring cloner assets (Chatterbox English, Chatterbox Hindi, Habibi Unified) are present")
    ensure_cloner_assets_downloaded()
    logger.info("Cloner service ready")
    yield


app = FastAPI(
    title=_server.title,
    description=_server.description,
    version=_server.version,
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, **_middleware.model_dump())

router = APIRouter(prefix=_server.base_path)
router.include_router(health_router)


@router.get("/cloners")
def list_cloners() -> dict[str, object]:
    """Return language → backend defaults."""
    return {
        "english": ClonerType.CHATTERBOX.value,
        "hindi": ClonerType.CHATTERBOX.value,
        "arabic": ClonerType.HABIBITTS.value,
        "indic": ClonerType.INDICF5.value,
    }


def _clone_one(request: CloneRequest, cloner_type: ClonerType | None) -> CloneResult:
    """Run one clone, waiting if another synthesis still holds the GPU."""
    if _CLONE_LOCK.locked():
        logger.info(
            "clone waiting language=%s; another synthesis is still running",
            request.language.value,
        )
    with _CLONE_LOCK:
        return clone_speech(request, cloner_type=cloner_type)


@router.post("/clone")
async def clone_voice(
    reference_audio: UploadFile = File(..., description="Reference clip (WAV/MP3, ~5–20s)"),
    reference_text: str = Form(..., min_length=1, description="Transcript of the reference clip"),
    source_text: str = Form(..., min_length=1, description="Text to speak in the cloned voice"),
    language: Language = Form(..., description="english | hindi | arabic | other Indic slugs"),
    cloner_type: ClonerType | None = Form(default=None, description="Optional backend override"),
    speed: float = Form(
        default=CLONE_SPEECH_SPEED,
        ge=CLONE_SPEECH_SPEED_MIN,
        le=CLONE_SPEECH_SPEED_MAX,
        description="Speaking rate (<1 slower, >1 faster)",
    ),
) -> Response:
    """Clone ``source_text`` in the reference speaker's voice. Returns a WAV body."""
    audio_bytes = await reference_audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty reference audio")

    backend = resolve_cloner_type(language, cloner_type)
    logger.info(
        "clone request language=%s backend=%s source_chars=%d speed=%.3f",
        language.value,
        backend.value,
        len(source_text),
        speed,
    )
    request = CloneRequest(
        reference_audio=audio_bytes,
        reference_text=reference_text.strip(),
        source_text=source_text.strip(),
        language=language,
        speed=speed,
    )
    try:
        result = await asyncio.to_thread(_clone_one, request, cloner_type)
    except Exception as exc:
        logger.exception("clone failed language=%s backend=%s", language.value, backend.value)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    return Response(
        content=result.audio_bytes,
        media_type="audio/wav",
        headers={
            "X-Audio-Duration": f"{result.duration:.3f}",
            "X-Cloner-Type": backend.value,
            "X-Language": language.value,
            "Content-Disposition": 'attachment; filename="clone.wav"',
        },
    )


app.include_router(router)
