"""Accountimate (Master OCR Platform) - FastAPI application entrypoint.

Run locally:
    uvicorn app:app --reload --port 8000

Then open http://127.0.0.1:8000/docs
"""
import logging
import time

from dotenv import load_dotenv

# Load .env before importing config or routes, so settings and the OCR engine
# pick up configuration at construction time.
load_dotenv()

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from starlette.exceptions import HTTPException as StarletteHTTPException  # noqa: E402

from config import get_settings  # noqa: E402
from routes import routers  # noqa: E402
from routes.schemas import ErrorResponse  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("master-ocr")

settings = get_settings()

DESCRIPTION = """
Schema-driven Document Intelligence. Send a document (PDF or image) plus the JSON
shape you want back, and get validated structured data.

**Extraction**

* `POST /extract` - primary endpoint, accepts a file upload or a URL. Requires an API key.
* `POST /demo/extract` - same operation without a key, for the public demo. Stricter limits.

**Discovery**

* `GET /examples` - example gallery: document, schema, and extracted output per type.
* `GET /demo` - demo limits and a starter schema.
* `GET /health` - liveness probe.

Authenticate by sending your key in the `X-API-Key` header.
"""

app = FastAPI(
    title="Accountimate API",
    description=DESCRIPTION,
    version="1.0.0",
)

# CORS is restricted to the configured frontend origins. Credentials are not
# allowed because auth travels in a header, not a cookie, so there is no reason
# to widen the policy.
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", settings.api_key_header],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log request outcome and token spend.

    Deliberately does not log request bodies. Bodies here contain customer
    documents, and responses contain extracted personal data; neither belongs in
    application logs.
    """
    started = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - started

    tokens = response.headers.get("x-token-usage", "")
    logger.info(
        "%s %s -> %s in %.2fs%s",
        request.method,
        request.url.path,
        response.status_code,
        elapsed,
        f" tokens={tokens}" if tokens else "",
    )
    return response


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Render HTTP errors in the documented error envelope."""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            code=_code_for_status(exc.status_code), message=str(exc.detail)
        ).model_dump(),
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            code="ValidationError",
            message="; ".join(
                f"{'.'.join(str(p) for p in err['loc'][1:])}: {err['msg']}"
                for err in exc.errors()
            )
            or "Request validation failed.",
        ).model_dump(),
    )


def _code_for_status(status_code: int) -> str:
    return {
        400: "BadRequest",
        401: "Unauthorized",
        404: "NotFound",
        413: "PayloadTooLarge",
        422: "ValidationError",
        429: "RateLimited",
        500: "InternalError",
        502: "SourceFetchError",
        504: "ModelTimeout",
    }.get(status_code, "Error")


for router in routers:
    app.include_router(router)


@app.get("/health", tags=["meta"], summary="Liveness probe")
def health():
    return {"status": "ok", "version": app.version}
