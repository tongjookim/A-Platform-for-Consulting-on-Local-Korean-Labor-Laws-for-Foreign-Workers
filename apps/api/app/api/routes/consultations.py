"""상담 접수 API (본문·연락처 암호화 저장)."""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlmodel import Session, select

from app.core.config import Settings, get_settings
from app.core.crypto import get_cipher
from app.db.models import Consultation
from app.db.session import get_session
from app.schemas.consultations import (
    ConsultationCreate,
    ConsultationCreatedOut,
    ConsultationDetailOut,
    ConsultationListItemOut,
)

router = APIRouter(prefix="/consultations", tags=["consultations"])

SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]

_MESSAGE_CONTEXT = "consultation.message"
_CONTACT_CONTEXT = "consultation.contact"


def require_admin(
    settings: SettingsDep,
    x_admin_key: Annotated[str | None, Header(alias="X-Admin-Key")] = None,
) -> None:
    if not x_admin_key or not secrets.compare_digest(x_admin_key, settings.admin_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="관리자 키가 필요합니다.",
        )


AdminDep = Annotated[None, Depends(require_admin)]


@router.post(
    "",
    response_model=ConsultationCreatedOut,
    status_code=status.HTTP_201_CREATED,
    summary="상담 접수",
)
def create_consultation(payload: ConsultationCreate, session: SessionDep) -> ConsultationCreatedOut:
    cipher = get_cipher()
    record = Consultation(
        locale=payload.locale,
        visa_code=payload.visa_code,
        category=payload.category,
        message_encrypted=cipher.encrypt(payload.message, context=_MESSAGE_CONTEXT),
        contact_encrypted=(
            cipher.encrypt(payload.contact, context=_CONTACT_CONTEXT) if payload.contact else None
        ),
        consent_given=payload.consent_given,
    )
    session.add(record)
    session.commit()
    session.refresh(record)

    return ConsultationCreatedOut(
        id=record.id,
        locale=record.locale,
        category=record.category,
        created_at=record.created_at,
    )


@router.get(
    "",
    response_model=list[ConsultationListItemOut],
    summary="상담 목록 (관리자)",
)
def list_consultations(
    _: AdminDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ConsultationListItemOut]:
    statement = (
        select(Consultation)
        .order_by(Consultation.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    records = session.exec(statement).all()
    return [
        ConsultationListItemOut(
            id=record.id,
            locale=record.locale,
            visa_code=record.visa_code,
            category=record.category,
            created_at=record.created_at,
            has_contact=bool(record.contact_encrypted),
        )
        for record in records
    ]


@router.get(
    "/{consultation_id}",
    response_model=ConsultationDetailOut,
    summary="상담 상세 (관리자, 복호화)",
)
def get_consultation(
    consultation_id: str, _: AdminDep, session: SessionDep
) -> ConsultationDetailOut:
    record = session.get(Consultation, consultation_id)
    if record is None:
        raise HTTPException(status_code=404, detail="상담 기록을 찾을 수 없습니다.")

    cipher = get_cipher()
    contact = (
        cipher.decrypt(record.contact_encrypted, context=_CONTACT_CONTEXT)
        if record.contact_encrypted
        else None
    )
    return ConsultationDetailOut(
        id=record.id,
        locale=record.locale,
        visa_code=record.visa_code,
        category=record.category,
        created_at=record.created_at,
        has_contact=contact is not None,
        message=cipher.decrypt(record.message_encrypted, context=_MESSAGE_CONTEXT),
        contact=contact,
    )
