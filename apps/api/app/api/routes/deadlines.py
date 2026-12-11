"""체류만료일·신고 기한 계산 API."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException

from app.domain.deadlines import assess_deadlines
from app.schemas.deadlines import DeadlineAssessRequest, DeadlineAssessmentOut
from app.schemas.mappers import to_deadline_assessment

router = APIRouter(prefix="/deadlines", tags=["deadlines"])

_MIN_DATE = date(1950, 1, 1)
_MAX_DATE = date(2100, 12, 31)


@router.post("/assess", response_model=DeadlineAssessmentOut, summary="일정 계산")
def assess(payload: DeadlineAssessRequest) -> DeadlineAssessmentOut:
    if not (_MIN_DATE <= payload.visa_expiry_date <= _MAX_DATE):
        raise HTTPException(status_code=422, detail="체류만료일이 허용 범위를 벗어났습니다.")
    if payload.employment_change_date and payload.employment_change_date > date.today():
        raise HTTPException(
            status_code=422, detail="취업정보 변동일은 오늘 이후일 수 없습니다."
        )

    result = assess_deadlines(
        expiry=payload.visa_expiry_date,
        today=date.today(),
        report_change_date=payload.employment_change_date,
    )
    return to_deadline_assessment(result)
