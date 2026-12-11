"""헬스체크 및 공식 자료 메타데이터 API."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException

from app.core.config import get_settings
from app.domain.deadlines import get_policy
from app.domain.rule_engine import get_repository
from app.schemas.meta import HealthOut, SourceCatalogOut

router = APIRouter(tags=["meta"])


@router.get("/health", response_model=HealthOut, summary="헬스체크")
def health() -> HealthOut:
    settings = get_settings()
    repository = get_repository()
    policy = get_policy()
    return HealthOut(
        status="ok",
        environment=settings.environment,
        visa_count=len(repository.visas),
        rule_pack_versions=sorted({visa.pack_version for visa in repository.visas.values()}),
        policy_pack_version=policy.pack_version,
    )


@router.get("/meta/sources", response_model=SourceCatalogOut, summary="공식 참고자료 목록")
def list_sources() -> SourceCatalogOut:
    path = get_settings().sources_file
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail="공식 자료 파일을 찾을 수 없습니다.") from exc
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail="공식 자료 파일 형식이 올바르지 않습니다.") from exc
    return SourceCatalogOut.model_validate(payload)
