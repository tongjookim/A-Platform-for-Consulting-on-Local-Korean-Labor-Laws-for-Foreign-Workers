"""도메인 객체 -> API 스키마 변환."""

from __future__ import annotations

from app.domain.deadlines import Checkpoint, DeadlineAssessment, ReportAssessment
from app.domain.rule_engine import RuleDecision, RuleRepository, VisaRule
from app.domain.types import DISCLAIMER, Industry, LocalizedText
from app.schemas.common import LocalizedTextOut, SourceRefOut
from app.schemas.deadlines import (
    CheckpointOut,
    DeadlineAssessmentOut,
    DeadlinePolicyOut,
    ReportOut,
)
from app.schemas.rules import (
    DataVersionOut,
    IndustryCountsOut,
    IndustryOut,
    IndustryRuleOut,
    RuleCheckOut,
    VisaDetailOut,
    VisaSummaryOut,
)


def to_localized(text: LocalizedText) -> LocalizedTextOut:
    return LocalizedTextOut(ko=text.ko, en=text.en)


def to_data_version(visa: VisaRule) -> DataVersionOut:
    return DataVersionOut(
        pack_version=visa.pack_version,
        effective_from=visa.effective_from,
        last_verified_at=visa.last_verified_at,
        review_due_at=visa.review_due_at,
        disclaimer=to_localized(DISCLAIMER),
    )


def to_visa_summary(visa: VisaRule, repository: RuleRepository) -> VisaSummaryOut:
    counts = repository.status_counts(visa.code)
    return VisaSummaryOut(
        code=visa.code,
        category=visa.category,
        names=dict(visa.names),
        summary=to_localized(visa.summary),
        part_time_allowed=visa.part_time_allowed,
        part_time_requires_permit=visa.part_time_requires_permit,
        max_weekly_hours=visa.max_weekly_hours,
        counts=IndustryCountsOut(**counts),
    )


def to_industry(industry: Industry) -> IndustryOut:
    return IndustryOut(code=industry.code, names=dict(industry.names))


def to_visa_detail(visa: VisaRule, repository: RuleRepository) -> VisaDetailOut:
    summary = to_visa_summary(visa, repository)
    industry_rules: list[IndustryRuleOut] = []
    for code, industry in repository.catalog.items():
        status, note = visa.status_for(code)
        industry_rules.append(
            IndustryRuleOut(
                industry_code=code,
                industry_names=dict(industry.names),
                status=status,
                note=to_localized(note) if note else None,
            )
        )

    return VisaDetailOut(
        **summary.model_dump(),
        industry_rules=industry_rules,
        conditions=[to_localized(item) for item in visa.conditions],
        sources=[
            SourceRefOut(title=item.title, url=item.url, checked_at=item.checked_at)
            for item in visa.sources
        ],
        data_version=to_data_version(visa),
    )


def to_rule_check(result: RuleDecision, repository: RuleRepository) -> RuleCheckOut:
    return RuleCheckOut(
        decision=result.decision,
        visa=to_visa_summary(result.visa, repository),
        industry=to_industry(result.industry),
        employment_type=result.employment_type,
        weekly_hours=result.weekly_hours,
        reasons=[to_localized(item) for item in result.reasons],
        required_actions=[to_localized(item) for item in result.required_actions],
        data_version=to_data_version(result.visa),
    )


def to_report(report: ReportAssessment) -> ReportOut:
    return ReportOut(
        change_date=report.change_date,
        deadline=report.deadline,
        days_left=report.days_left,
        status=report.status,
    )


def to_checkpoint(checkpoint: Checkpoint) -> CheckpointOut:
    return CheckpointOut(
        code=checkpoint.code,
        date=checkpoint.date,
        status=checkpoint.status,
        message=to_localized(checkpoint.message),
    )


def to_deadline_assessment(assessment: DeadlineAssessment) -> DeadlineAssessmentOut:
    policy = assessment.policy
    return DeadlineAssessmentOut(
        today=assessment.today,
        expiry=assessment.expiry,
        days_remaining=assessment.days_remaining,
        apply_from=assessment.apply_from,
        apply_by=assessment.apply_by,
        extension_status=assessment.extension_status,
        days_until_apply_from=assessment.days_until_apply_from,
        report=to_report(assessment.report) if assessment.report else None,
        checkpoints=[to_checkpoint(item) for item in assessment.checkpoints],
        policy=DeadlinePolicyOut(
            pack_version=policy.pack_version,
            extension_window_months_before=policy.extension_window_months_before,
            closing_soon_days=policy.closing_soon_days,
            urgent_days=policy.urgent_days,
            employment_change_report_days=policy.employment_change_report_days,
        ),
    )
