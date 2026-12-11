"""FastAPI 애플리케이션 진입점."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import consultations, deadlines, meta, rules
from app.core.config import get_settings
from app.db.session import init_db
from app.domain.deadlines import get_policy
from app.domain.rule_engine import get_repository

APP_DESCRIPTION = """
체류자격별 취업 가능 업종 판단, 체류기간 연장·취업정보 변경신고 기한 계산,
다국어 노무 상담 접수를 제공하는 내부 API입니다.

규칙 데이터는 `apps/api/data/rules` 의 버전 관리된 JSON 팩을 사용하며,
모든 응답에는 규칙 버전과 최종 확인일이 포함됩니다.
"""


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    settings.validate_for_environment()
    init_db()
    get_repository()  # 규칙 팩 검증 (오류 시 즉시 실패)
    get_policy()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="체류·취업·노무 상담 API",
        description=APP_DESCRIPTION,
        version="0.1.0",
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-Admin-Key"],
    )

    for router in (meta.router, rules.router, deadlines.router, consultations.router):
        application.include_router(router, prefix=settings.api_v1_prefix)

    return application


app = create_app()
