"""일정 계산 스키마."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import Field

from app.schemas.common import CamelModel, LocalizedTextOut

ExtensionStatus = Literal["too_early", "open", "closing_soon", "urgent", "expired"]
ReportStatus = Literal["open", "urgent", "overdue"]
CheckpointStatus = Literal["past", "today", "upcoming"]


class DeadlineAssessRequest(CamelModel):
    visa_expiry_date: date
    employment_change_date: date | None = None


class ReportOut(CamelModel):
    change_date: date
    deadline: date
    days_left: int
    status: ReportStatus


class CheckpointOut(CamelModel):
    code: str
    date: date
    status: CheckpointStatus
    message: LocalizedTextOut


class DeadlinePolicyOut(CamelModel):
    pack_version: str
    extension_window_months_before: int = Field(ge=1, le=24)
    closing_soon_days: int = Field(ge=0, le=365)
    urgent_days: int = Field(ge=0, le=365)
    employment_change_report_days: int = Field(ge=0, le=365)


class DeadlineAssessmentOut(CamelModel):
    today: date
    expiry: date
    days_remaining: int
    apply_from: date
    apply_by: date
    extension_status: ExtensionStatus
    days_until_apply_from: int
    report: ReportOut | None = None
    checkpoints: list[CheckpointOut]
    policy: DeadlinePolicyOut
