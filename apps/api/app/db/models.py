"""DB 모델."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid4().hex


class Consultation(SQLModel, table=True):
    """상담 접수 기록. 본문과 연락처는 암호화된 문자열로 저장한다."""

    __tablename__ = "consultations"

    id: str = Field(default_factory=_new_id, primary_key=True)
    locale: str = Field(default="ko", index=True, max_length=8)
    visa_code: str | None = Field(default=None, max_length=8)
    category: str = Field(default="other", max_length=32)
    message_encrypted: str
    contact_encrypted: str | None = None
    consent_given: bool = Field(default=False)
    created_at: datetime = Field(default_factory=_utcnow)
