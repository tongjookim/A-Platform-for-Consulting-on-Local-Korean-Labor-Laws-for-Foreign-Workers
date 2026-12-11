"""상담 접수 스키마."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.core.locales import Locale
from app.schemas.common import CamelModel

ConsultationCategory = Literal["visa", "wage", "contract", "dismissal", "workplace", "other"]


def _strip_optional(value: object) -> object:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return value


class ConsultationCreate(CamelModel):
    locale: Locale = "ko"
    visa_code: str | None = Field(default=None, max_length=8)
    category: ConsultationCategory = "other"
    message: str = Field(min_length=10, max_length=2000)
    contact: str | None = Field(default=None, max_length=100)
    consent_given: bool

    @field_validator("message", "contact", mode="before")
    @classmethod
    def _normalize_text(cls, value: object) -> object:
        return _strip_optional(value)

    @field_validator("visa_code", mode="before")
    @classmethod
    def _normalize_visa_code(cls, value: object) -> object:
        stripped = _strip_optional(value)
        return stripped.upper() if isinstance(stripped, str) else stripped

    @field_validator("consent_given")
    @classmethod
    def _require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("개인정보 수집·이용에 동의해야 접수할 수 있습니다.")
        return value


class ConsultationCreatedOut(CamelModel):
    id: str
    status: Literal["received"] = "received"
    locale: str
    category: str
    created_at: datetime


class ConsultationListItemOut(CamelModel):
    id: str
    locale: str
    visa_code: str | None = None
    category: str
    created_at: datetime
    has_contact: bool


class ConsultationDetailOut(ConsultationListItemOut):
    message: str
    contact: str | None = None
