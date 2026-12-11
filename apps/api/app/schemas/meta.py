"""공식 자료/헬스체크 스키마."""

from __future__ import annotations

from pydantic import Field

from app.schemas.common import CamelModel


class SourceItemOut(CamelModel):
    id: str
    category: str
    name: dict[str, str]
    url: str
    phone: str | None = None
    description: dict[str, str]


class SourceCatalogOut(CamelModel):
    schema_version: int
    updated_at: str
    items: list[SourceItemOut]


class HealthOut(CamelModel):
    status: str
    environment: str
    visa_count: int = Field(ge=0)
    rule_pack_versions: list[str]
    policy_pack_version: str
