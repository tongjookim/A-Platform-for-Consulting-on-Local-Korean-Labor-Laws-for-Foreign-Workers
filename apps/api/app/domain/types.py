"""도메인 공통 타입과 안내 문구."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LocalizedText:
    ko: str
    en: str


@dataclass(frozen=True, slots=True)
class Industry:
    code: str
    names: dict[str, str]


@dataclass(frozen=True, slots=True)
class SourceRef:
    title: str
    url: str
    checked_at: str | None = None


DISCLAIMER = LocalizedText(
    ko=(
        "이 서비스는 정보 제공과 절차 안내를 위한 도구이며, 법적 판단이나 행정 처분을 "
        "대신하지 않습니다. 최종 허가 여부는 관할 출입국·외국인관서, 고용노동부, "
        "노동위원회, 법원 등의 판단에 따릅니다."
    ),
    en=(
        "This service provides information and procedural guidance only. It does not "
        "replace legal advice or administrative decisions. Final decisions rest with the "
        "competent immigration office, Ministry of Employment and Labor, Labor Relations "
        "Commission, or courts."
    ),
)
