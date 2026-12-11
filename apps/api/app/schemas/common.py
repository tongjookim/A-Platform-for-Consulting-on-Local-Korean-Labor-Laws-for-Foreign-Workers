"""공통 스키마."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """JSON은 camelCase, 파이썬은 snake_case로 사용하는 기본 모델."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class LocalizedTextOut(CamelModel):
    ko: str
    en: str


class SourceRefOut(CamelModel):
    title: str
    url: str
    checked_at: str | None = None
