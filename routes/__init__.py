from .examples_routes import router as examples_router
from .extract_routes import router as extract_router
from .ocr_routes import router as ocr_router

# Order matters only for docs presentation: the v1 surface first, then the
# legacy prefixed routes.
routers = [extract_router, examples_router, ocr_router]

__all__ = ["routers", "extract_router", "examples_router", "ocr_router"]
