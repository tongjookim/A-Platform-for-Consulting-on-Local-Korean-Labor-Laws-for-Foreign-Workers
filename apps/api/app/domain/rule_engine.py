"""체류자격별 취업 가능 업종 규칙 엔진.

규칙 팩은 `data/rules/visas/*.json` 에 버전 정보와 함께 저장되며,
법령·고시 개정 시 JSON만 교체하고 packVersion / lastVerifiedAt 을 갱신합니다.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from app.domain.types import Industry, LocalizedText, SourceRef

IndustryStatus = Literal["allowed", "conditional", "restricted"]
Decision = Literal["allowed", "conditional", "restricted", "unknown"]
EmploymentType = Literal["full_time", "part_time"]

VALID_STATUSES: frozenset[str] = frozenset({"allowed", "conditional", "restricted"})


class RuleDataError(RuntimeError):
    """규칙 팩 JSON이 스키마와 맞지 않을 때 발생."""


class UnknownVisaError(KeyError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class VisaRule:
    code: str
    category: str
    names: dict[str, str]
    summary: LocalizedText
    part_time_allowed: bool
    part_time_requires_permit: bool
    max_weekly_hours: int | None
    default_status: IndustryStatus
    industry_rules: dict[str, tuple[IndustryStatus, LocalizedText | None]]
    conditions: tuple[LocalizedText, ...]
    sources: tuple[SourceRef, ...]
    pack_version: str
    effective_from: str
    last_verified_at: str
    review_due_at: str | None

    def status_for(self, industry_code: str) -> tuple[IndustryStatus, LocalizedText | None]:
        return self.industry_rules.get(industry_code, (self.default_status, None))


@dataclass(frozen=True, slots=True)
class RuleDecision:
    decision: Decision
    visa: VisaRule
    industry: Industry
    employment_type: EmploymentType
    weekly_hours: int | None
    reasons: tuple[LocalizedText, ...]
    required_actions: tuple[LocalizedText, ...]


def _localized(value: Any, *, path: str) -> LocalizedText:
    if isinstance(value, str):
        return LocalizedText(ko=value, en=value)
    if not isinstance(value, dict) or not value.get("ko"):
        raise RuleDataError(f"{path}: 'ko' 텍스트가 필요합니다.")
    ko = str(value["ko"]).strip()
    en = str(value.get("en") or ko).strip()
    if not ko:
        raise RuleDataError(f"{path}: 'ko' 텍스트가 비어 있습니다.")
    return LocalizedText(ko=ko, en=en)


def _status(value: Any, *, path: str) -> IndustryStatus:
    if value not in VALID_STATUSES:
        raise RuleDataError(f"{path}: status는 allowed|conditional|restricted 중 하나여야 합니다.")
    return value  # type: ignore[return-value]


def _names(value: Any, *, path: str) -> dict[str, str]:
    if not isinstance(value, dict) or not value.get("ko"):
        raise RuleDataError(f"{path}: names.ko 가 필요합니다.")
    return {str(key): str(text) for key, text in value.items() if text}


class RuleRepository:
    """JSON 규칙 팩과 업종 카탈로그를 읽어 판단 결과를 만든다."""

    def __init__(self, rules_dir: Path) -> None:
        self._rules_dir = rules_dir
        self._lock = threading.RLock()
        self._visas: dict[str, VisaRule] = {}
        self._catalog: dict[str, Industry] = {}
        self.reload()

    # ------------------------------------------------------------------ load
    @property
    def visas(self) -> dict[str, VisaRule]:
        return self._visas

    @property
    def catalog(self) -> dict[str, Industry]:
        return self._catalog

    def reload(self) -> None:
        with self._lock:
            catalog = self._load_catalog(self._rules_dir / "catalog" / "industries.json")
            visas = self._load_visas(self._rules_dir / "visas", catalog)
            self._catalog = catalog
            self._visas = visas

    @staticmethod
    def _load_catalog(path: Path) -> dict[str, Industry]:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise RuleDataError(f"업종 카탈로그를 찾을 수 없습니다: {path}") from exc

        catalog: dict[str, Industry] = {}
        for index, item in enumerate(payload.get("industries", [])):
            try:
                code = str(item["code"]).strip()
                names = _names(item.get("names"), path=f"industries[{index}].names")
            except (KeyError, TypeError) as exc:
                raise RuleDataError(f"industries[{index}] 형식이 올바르지 않습니다.") from exc
            if code in catalog:
                raise RuleDataError(f"업종 코드가 중복됩니다: {code}")
            catalog[code] = Industry(code=code, names=names)

        if not catalog:
            raise RuleDataError("업종 카탈로그가 비어 있습니다.")
        return catalog

    def _load_visas(
        self, visas_dir: Path, catalog: dict[str, Industry]
    ) -> dict[str, VisaRule]:
        files = sorted(visas_dir.glob("*.json"))
        if not files:
            raise RuleDataError(f"규칙 팩이 없습니다: {visas_dir}")

        visas: dict[str, VisaRule] = {}
        for file in files:
            visa = self._parse_visa(file, catalog)
            if visa.code in visas:
                raise RuleDataError(f"체류자격 코드가 중복됩니다: {visa.code}")
            visas[visa.code] = visa
        return visas

    @staticmethod
    def _parse_visa(path: Path, catalog: dict[str, Industry]) -> VisaRule:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            visa = payload["visa"]
            code = str(visa["code"]).strip()
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise RuleDataError(f"{path.name}: JSON 구조가 올바르지 않습니다.") from exc

        policy = visa.get("industryPolicy") or {}
        default_status = _status(policy.get("defaultStatus", "restricted"), path=f"{code}.defaultStatus")

        rules: dict[str, tuple[IndustryStatus, LocalizedText | None]] = {}
        for index, entry in enumerate(policy.get("rules", [])):
            industry_code = str(entry.get("code", "")).strip()
            if industry_code not in catalog:
                raise RuleDataError(
                    f"{path.name}: 알 수 없는 업종 코드 '{industry_code}' (rules[{index}])"
                )
            status = _status(entry.get("status"), path=f"{code}.rules[{index}].status")
            note = (
                _localized(entry["note"], path=f"{code}.rules[{index}].note")
                if entry.get("note")
                else None
            )
            rules[industry_code] = (status, note)

        conditions = tuple(
            _localized(item, path=f"{code}.conditions[{index}]")
            for index, item in enumerate(visa.get("conditions", []))
        )
        sources = tuple(
            SourceRef(
                title=str(item.get("title", "")).strip(),
                url=str(item.get("url", "")).strip(),
                checked_at=item.get("checkedAt"),
            )
            for item in visa.get("sources", [])
            if item.get("url")
        )

        return VisaRule(
            code=code,
            category=str(visa.get("category", "기타")),
            names=_names(visa.get("names"), path=f"{code}.names"),
            summary=_localized(visa.get("summary"), path=f"{code}.summary"),
            part_time_allowed=bool(visa.get("partTimeAllowed", False)),
            part_time_requires_permit=bool(visa.get("partTimeRequiresPermit", False)),
            max_weekly_hours=visa.get("maxWeeklyHours"),
            default_status=default_status,
            industry_rules=rules,
            conditions=conditions,
            sources=sources,
            pack_version=str(payload.get("packVersion", "unversioned")),
            effective_from=str(payload.get("effectiveFrom", "")),
            last_verified_at=str(payload.get("lastVerifiedAt", "")),
            review_due_at=payload.get("reviewDueAt"),
        )

    # ---------------------------------------------------------------- query
    def get(self, visa_code: str) -> VisaRule:
        visa = self._visas.get(visa_code.upper())
        if visa is None:
            raise UnknownVisaError(visa_code)
        return visa

    def status_counts(self, visa_code: str) -> dict[str, int]:
        visa = self.get(visa_code)
        counts = {"allowed": 0, "conditional": 0, "restricted": 0}
        for industry_code in self._catalog:
            status, _ = visa.status_for(industry_code)
            counts[status] += 1
        return counts

    def evaluate(
        self,
        visa_code: str,
        industry_code: str,
        employment_type: EmploymentType = "full_time",
        weekly_hours: int | None = None,
    ) -> RuleDecision:
        visa = self.get(visa_code)
        industry = self._catalog.get(industry_code)
        if industry is None:
            raise KeyError(f"알 수 없는 업종 코드: {industry_code}")

        status, note = visa.status_for(industry.code)
        reasons: list[LocalizedText] = []
        actions: list[LocalizedText] = []
        industry_ko = industry.names.get("ko", industry.code)
        industry_en = industry.names.get("en", industry.code)

        if status == "conditional":
            decision: Decision = "conditional"
            reasons.append(
                note
                or LocalizedText(
                    ko=f"{industry_ko}은(는) 조건을 충족할 때만 취업할 수 있습니다.",
                    en=f"{industry_en} is allowed only when specific conditions are met.",
                )
            )
            actions.append(
                LocalizedText(
                    ko="체류자격별 세부 조건과 사업장 요건을 확인하세요.",
                    en="Check the detailed conditions and workplace requirements for this status.",
                )
            )
        elif status == "restricted":
            decision = "restricted"
            reasons.append(
                note
                or LocalizedText(
                    ko=f"{industry_ko}은(는) 이 체류자격으로 취업할 수 없는 업종입니다.",
                    en=f"{industry_en} is not allowed for this status.",
                )
            )
            actions.append(
                LocalizedText(
                    ko="다른 체류자격 또는 체류자격 외 활동허가 취득을 검토하세요.",
                    en="Consider another status or a permit for activities outside your status.",
                )
            )
        else:
            decision = "allowed"
            reasons.append(
                LocalizedText(
                    ko=f"{industry_ko}은(는) 이 체류자격으로 취업 가능한 업종입니다.",
                    en=f"{industry_en} is an allowed industry for this status.",
                )
            )

        if employment_type == "part_time":
            if not visa.part_time_allowed:
                decision = "restricted"
                reasons.append(
                    LocalizedText(
                        ko="이 체류자격은 시간제 취업이 원칙적으로 허용되지 않습니다.",
                        en="Part-time work is not permitted for this status in principle.",
                    )
                )
                actions.append(
                    LocalizedText(
                        ko="시간제 취업 허가 요건을 관할 출입국·외국인관서에 확인하세요.",
                        en="Ask the competent immigration office about part-time work permit requirements.",
                    )
                )
            else:
                if visa.part_time_requires_permit and decision == "allowed":
                    decision = "conditional"
                    reasons.append(
                        LocalizedText(
                            ko="시간제 취업에는 사전 허가가 필요합니다.",
                            en="A prior permit is required for part-time work.",
                        )
                    )
                    actions.append(
                        LocalizedText(
                            ko="시간제 취업 허가를 신청한 뒤 근로를 시작하세요.",
                            en="Apply for a part-time work permit before starting work.",
                        )
                    )
                if (
                    weekly_hours is not None
                    and visa.max_weekly_hours is not None
                    and weekly_hours > visa.max_weekly_hours
                ):
                    decision = "conditional"
                    reasons.append(
                        LocalizedText(
                            ko=(
                                f"주당 {weekly_hours}시간은 허용 기준"
                                f"({visa.max_weekly_hours}시간)을 초과합니다."
                            ),
                            en=(
                                f"{weekly_hours} hours per week exceeds the limit of "
                                f"{visa.max_weekly_hours} hours."
                            ),
                        )
                    )
                    actions.append(
                        LocalizedText(
                            ko="허용 근로시간 내로 근무시간을 조정하거나 별도 허가를 확인하세요.",
                            en="Adjust hours within the limit or check whether an additional permit is required.",
                        )
                    )

        return RuleDecision(
            decision=decision,
            visa=visa,
            industry=industry,
            employment_type=employment_type,
            weekly_hours=weekly_hours,
            reasons=tuple(reasons),
            required_actions=tuple(actions),
        )


_repository: RuleRepository | None = None
_repository_lock = threading.Lock()


def get_repository() -> RuleRepository:
    global _repository
    if _repository is None:
        with _repository_lock:
            if _repository is None:
                from app.core.config import get_settings

                _repository = RuleRepository(get_settings().rules_dir)
    return _repository
