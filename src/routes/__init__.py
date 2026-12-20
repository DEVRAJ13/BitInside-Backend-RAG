from fastapi import APIRouter
from src.routes.auth_routes import router as auth_router

# API v1: every route here is served under /api/v1
v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
