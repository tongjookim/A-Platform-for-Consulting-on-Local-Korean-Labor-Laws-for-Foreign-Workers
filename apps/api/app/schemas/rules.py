"""규칙 조회/판단 스키마."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from app.core.locales import Locale
from app.schemas.common import CamelModel, LocalizedTextOut, SourceRefOut

IndustryStatus = Literal["allowed", "conditional", "restricted"]
Decision = Literal["allowed", "conditional", "restricted", "unknown"]


class IndustryCountsOut(CamelModel):
    allowed: int
    conditional: int
    restricted: int


class IndustryOut(CamelModel):
    code: str
    names: dict[str, str]


class IndustryRuleOut(CamelModel):
    industry_code: str
    industry_names: dict[str, str]
    status: IndustryStatus
    note: LocalizedTextOut | None = None


class DataVersionOut(CamelModel):
    pack_version: str
    effective_from: str
    last_verified_at: str
    review_due_at: str | None = None
    disclaimer: LocalizedTextOut


class VisaSummaryOut(CamelModel):
    code: str
    category: str
    names: dict[str, str]
    summary: LocalizedTextOut
    part_time_allowed: bool
    part_time_requires_permit: bool
    max_weekly_hours: int | None = None
    counts: IndustryCountsOut


class VisaDetailOut(VisaSummaryOut):
    industry_rules: list[IndustryRuleOut]
    conditions: list[LocalizedTextOut]
    sources: list[SourceRefOut]
    data_version: DataVersionOut


class RuleCheckRequest(CamelModel):
    visa_code: str = Field(min_length=2, max_length=8)
    industry_code: str = Field(min_length=2, max_length=8)
    employment_type: Literal["full_time", "part_time"] = "full_time"
    weekly_hours: int | None = Field(default=None, ge=1, le=80)

    @field_validator("visa_code", "industry_code")
    @classmethod
    def _normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class RuleCheckOut(CamelModel):
    decision: Decision
    visa: VisaSummaryOut
    industry: IndustryOut
    employment_type: Literal["full_time", "part_time"]
    weekly_hours: int | None = None
    reasons: list[LocalizedTextOut]
    required_actions: list[LocalizedTextOut]
    data_version: DataVersionOut


class LocaleQuery(CamelModel):
    locale: Locale = "ko"
