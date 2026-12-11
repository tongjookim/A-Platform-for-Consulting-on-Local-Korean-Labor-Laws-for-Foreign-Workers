"""체류자격 규칙 조회/판단 API."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.domain.rule_engine import UnknownVisaError, get_repository
from app.schemas.mappers import to_industry, to_rule_check, to_visa_detail, to_visa_summary
from app.schemas.rules import (
    IndustryOut,
    RuleCheckOut,
    RuleCheckRequest,
    VisaDetailOut,
    VisaSummaryOut,
)

router = APIRouter(prefix="/rules", tags=["rules"])


@router.get("/visas", response_model=list[VisaSummaryOut], summary="체류자격 목록")
def list_visas() -> list[VisaSummaryOut]:
    repository = get_repository()
    return [to_visa_summary(visa, repository) for visa in repository.visas.values()]


@router.get("/visas/{code}", response_model=VisaDetailOut, summary="체류자격 상세")
def get_visa(code: str) -> VisaDetailOut:
    repository = get_repository()
    try:
        visa = repository.get(code)
    except UnknownVisaError as exc:
        raise HTTPException(
            status_code=404, detail=f"체류자격 '{code}' 정보를 찾을 수 없습니다."
        ) from exc
    return to_visa_detail(visa, repository)


@router.get("/catalog/industries", response_model=list[IndustryOut], summary="업종 카탈로그")
def list_industries() -> list[IndustryOut]:
    repository = get_repository()
    return [to_industry(industry) for industry in repository.catalog.values()]


@router.post("/check", response_model=RuleCheckOut, summary="취업 가능 여부 판단")
def check_rule(payload: RuleCheckRequest) -> RuleCheckOut:
    repository = get_repository()
    try:
        result = repository.evaluate(
            visa_code=payload.visa_code,
            industry_code=payload.industry_code,
            employment_type=payload.employment_type,
            weekly_hours=payload.weekly_hours,
        )
    except UnknownVisaError as exc:
        raise HTTPException(
            status_code=404, detail=f"체류자격 '{payload.visa_code}' 정보를 찾을 수 없습니다."
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=404, detail=f"업종 '{payload.industry_code}' 정보를 찾을 수 없습니다."
        ) from exc
    return to_rule_check(result, repository)
