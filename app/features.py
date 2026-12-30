from fastapi import APIRouter

from .poetry import moderation, rhymes

router = APIRouter(prefix="/api/v1")
router.include_router(rhymes.router)
router.include_router(moderation.router)
