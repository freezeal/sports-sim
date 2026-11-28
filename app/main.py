import logging

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin, auth, bets, lifestyle, matches, scout, sports, wallet
from app.core.config import DEFAULT_SECRET, get_settings

logger = logging.getLogger("sports_sim")


def create_app() -> FastAPI:
    settings = get_settings()
    if settings.secret_key == DEFAULT_SECRET:
        logger.warning("기본 SECRET_KEY를 사용 중입니다. .env에서 SPORTSSIM_SECRET_KEY를 설정하세요.")

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="실제 팀·선수 데이터 기반 가상 스포츠 경기 시뮬레이션 & 예측 게임 API",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api = APIRouter(prefix=settings.api_prefix)
    api.include_router(auth.router)
    api.include_router(wallet.router)
    api.include_router(sports.router)
    api.include_router(matches.router)
    api.include_router(bets.router)
    api.include_router(lifestyle.router)
    api.include_router(scout.router)
    api.include_router(admin.router)
    app.include_router(api)

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()
