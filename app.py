"""Master OCR Platform - FastAPI application entrypoint.

Run locally:
    uvicorn app:app --reload --port 8000

Then open http://127.0.0.1:8000/docs
"""
import json
import logging
from datetime import datetime

from dotenv import load_dotenv

# Load .env before importing routes, so the OCR engine picks up credentials
# at construction time.
load_dotenv()

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from routes import routers  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("master-ocr")

app = FastAPI(
    title="Master OCR Platform",
    description=(
        "Schema-driven, document-agnostic OCR extraction. Send a document "
        "(PDF or image) plus the JSON shape you want back."
    ),
    version="1.0.0",
)

# NOTE: CORS is fully open and there is no authentication layer. This is fine
# for local use and demos. Put this behind an API gateway, reverse proxy, or add
# your own auth dependency before exposing it on a public network.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = datetime.now()
    body_bytes = await request.body()

    logger.info("%s %s", request.method, request.url.path)
    if body_bytes:
        try:
            logger.debug("payload: %s", json.dumps(json.loads(body_bytes), indent=2))
        except (ValueError, TypeError):
            logger.debug("payload (raw, %d bytes)", len(body_bytes))

    response = await call_next(request)
    elapsed = (datetime.now() - started).total_seconds()
    logger.info("%s %s -> %s in %.2fs", request.method, request.url.path,
                response.status_code, elapsed)
    return response


for router in routers:
    app.include_router(router)


@app.get("/health", tags=["meta"], summary="Liveness probe")
def health():
    return {"status": "ok"}
