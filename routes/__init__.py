from .ocr_routes import router as ocr_router

routers = [ocr_router]

__all__ = ["routers", "ocr_router"]
