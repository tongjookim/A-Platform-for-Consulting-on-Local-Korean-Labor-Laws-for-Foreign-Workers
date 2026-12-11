"""체류만료일·취업정보 변경신고 기한 계산."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Literal

from dateutil.relativedelta import relativedelta

from app.domain.types import LocalizedText

ExtensionStatus = Literal["too_early", "open", "closing_soon", "urgent", "expired"]
ReportStatus = Literal["open", "urgent", "overdue"]
CheckpointStatus = Literal["past", "today", "upcoming"]


@dataclass(frozen=True, slots=True)
class DeadlinePolicy:
    pack_version: str
    extension_window_months_before: int
    closing_soon_days: int
    urgent_days: int
    employment_change_report_days: int


@dataclass(frozen=True, slots=True)
class ReportAssessment:
    change_date: date
    deadline: date
    days_left: int
    status: ReportStatus


@dataclass(frozen=True, slots=True)
class Checkpoint:
    code: str
    date: date
    status: CheckpointStatus
    message: LocalizedText


@dataclass(frozen=True, slots=True)
class DeadlineAssessment:
    today: date
    expiry: date
    days_remaining: int
    apply_from: date
    apply_by: date
    extension_status: ExtensionStatus
    days_until_apply_from: int
    report: ReportAssessment | None
    checkpoints: tuple[Checkpoint, ...]
    policy: DeadlinePolicy


def load_policy(path: Path) -> DeadlinePolicy:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RuntimeError(f"일정 정책 파일을 찾을 수 없습니다: {path}") from exc

    return DeadlinePolicy(
        pack_version=str(payload.get("packVersion", "unversioned")),
        extension_window_months_before=int(payload.get("extensionWindowMonthsBefore", 4)),
        closing_soon_days=int(payload.get("closingSoonDays", 30)),
        urgent_days=int(payload.get("urgentDays", 7)),
        employment_change_report_days=int(payload.get("employmentChangeReportDays", 15)),
    )


@lru_cache
def get_policy() -> DeadlinePolicy:
    from app.core.config import get_settings

    return load_policy(get_settings().rules_dir / "policy.json")


def _checkpoint_status(target: date, today: date) -> CheckpointStatus:
    if target < today:
        return "past"
    if target == today:
        return "today"
    return "upcoming"


def _extension_message(status: ExtensionStatus) -> LocalizedText:
    if status == "expired":
        return LocalizedText(
            ko="체류기간이 만료되었습니다. 즉시 관할 출입국·외국인관서에 문의하세요.",
            en="Your permitted stay has expired. Contact the immigration office immediately.",
        )
    if status == "urgent":
        return LocalizedText(
            ko="체류기간이 곧 만료됩니다. 가능한 한 빨리 연장을 신청하세요.",
            en="Your stay expires very soon. Apply for an extension as soon as possible.",
        )
    if status == "closing_soon":
        return LocalizedText(
            ko="연장 신청 마감이 가까워졌습니다. 하이코리아에서 신청하세요.",
            en="The extension deadline is approaching. Apply via Hi Korea.",
        )
    if status == "too_early":
        return LocalizedText(
            ko="아직 연장 신청 가능 기간이 시작되지 않았습니다. 시작일에 다시 확인하세요.",
            en="The extension window has not opened yet. Check again on the opening date.",
        )
    return LocalizedText(
        ko="지금 체류기간 연장을 신청할 수 있습니다. 만료일 전까지 허가를 받아야 합니다.",
        en="You can apply for an extension now. Get approval before the expiry date.",
    )


def _report_message(status: ReportStatus) -> LocalizedText:
    if status == "overdue":
        return LocalizedText(
            ko="신고 기한이 지났습니다. 지체 없이 관할 출입국·외국인관서에 문의하세요.",
            en="The reporting deadline has passed. Contact the immigration office without delay.",
        )
    if status == "urgent":
        return LocalizedText(
            ko="신고 기한이 임박했습니다. 지금 신고하세요.",
            en="The reporting deadline is near. Report now.",
        )
    return LocalizedText(
        ko="취업정보 변경신고 기한 내에 신고할 수 있습니다.",
        en="You can still report the change within the deadline.",
    )


def assess_deadlines(
    *,
    expiry: date,
    today: date,
    report_change_date: date | None = None,
    policy: DeadlinePolicy | None = None,
) -> DeadlineAssessment:
    policy = policy or get_policy()

    days_remaining = (expiry - today).days
    apply_from = expiry - relativedelta(months=policy.extension_window_months_before)
    apply_by = expiry

    if days_remaining < 0:
        extension_status: ExtensionStatus = "expired"
    elif days_remaining <= policy.urgent_days:
        extension_status = "urgent"
    elif today < apply_from:
        extension_status = "too_early"
    elif days_remaining <= policy.closing_soon_days:
        extension_status = "closing_soon"
    else:
        extension_status = "open"

    report: ReportAssessment | None = None
    if report_change_date is not None:
        deadline = report_change_date + timedelta(days=policy.employment_change_report_days)
        days_left = (deadline - today).days
        if days_left < 0:
            report_status: ReportStatus = "overdue"
        elif days_left <= 3:
            report_status = "urgent"
        else:
            report_status = "open"
        report = ReportAssessment(
            change_date=report_change_date,
            deadline=deadline,
            days_left=days_left,
            status=report_status,
        )

    checkpoints: list[Checkpoint] = [
        Checkpoint(
            code="extension_window_start",
            date=apply_from,
            status=_checkpoint_status(apply_from, today),
            message=LocalizedText(
                ko=f"체류기간 연장 신청이 가능해지는 날입니다. (만료 {policy.extension_window_months_before}개월 전)",
                en=f"Extension applications open on this date ({policy.extension_window_months_before} months before expiry).",
            ),
        ),
        Checkpoint(
            code="visa_expiry",
            date=expiry,
            status=_checkpoint_status(expiry, today),
            message=LocalizedText(
                ko="체류기간 만료일입니다. 이 날 전까지 연장 허가를 받아야 합니다.",
                en="This is the expiry date of your permitted stay. Get approval before this date.",
            ),
        ),
    ]

    if report is not None:
        checkpoints.append(
            Checkpoint(
                code="employment_change_report",
                date=report.deadline,
                status=_checkpoint_status(report.deadline, today),
                message=LocalizedText(
                    ko=f"취업정보 변경신고 기한입니다. (변동일로부터 {policy.employment_change_report_days}일 이내)",
                    en=f"Deadline to report the employment change (within {policy.employment_change_report_days} days of the change).",
                ),
            )
        )

    return DeadlineAssessment(
        today=today,
        expiry=expiry,
        days_remaining=days_remaining,
        apply_from=apply_from,
        apply_by=apply_by,
        extension_status=extension_status,
        days_until_apply_from=(apply_from - today).days,
        report=report,
        checkpoints=tuple(sorted(checkpoints, key=lambda item: item.date)),
        policy=policy,
    )
