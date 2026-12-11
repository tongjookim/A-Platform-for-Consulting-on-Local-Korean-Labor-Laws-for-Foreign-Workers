"""지원 로케일 정의 (프론트엔드 apps/web/src/i18n/routing.ts 와 동일하게 유지)."""

from __future__ import annotations

from typing import get_args

from typing import Literal

SUPPORTED_LOCALES: tuple[str, ...] = (
    "ko",
    "en",
    "zh",
    "vi",
    "th",
    "tl",
    "id",
    "uz",
    "km",
    "ne",
)

Locale = Literal["ko", "en", "zh", "vi", "th", "tl", "id", "uz", "km", "ne"]

if set(get_args(Locale)) != set(SUPPORTED_LOCALES):  # pragma: no cover - 방어적 검사
    raise RuntimeError("Locale 타입과 SUPPORTED_LOCALES 목록이 일치하지 않습니다.")
