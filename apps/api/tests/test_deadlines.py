from __future__ import annotations

from datetime import date

from app.domain.deadlines import DeadlinePolicy, assess_deadlines

POLICY = DeadlinePolicy(
    pack_version="test",
    extension_window_months_before=4,
    closing_soon_days=30,
    urgent_days=7,
    employment_change_report_days=15,
)


def test_too_early_when_before_window() -> None:
    result = assess_deadlines(
        expiry=date(2027, 6, 30), today=date(2026, 12, 11), policy=POLICY
    )
    assert result.extension_status == "too_early"
    assert result.apply_from == date(2027, 2, 28)
    assert result.days_remaining == 201


def test_open_when_inside_window() -> None:
    result = assess_deadlines(
        expiry=date(2027, 2, 15), today=date(2026, 12, 11), policy=POLICY
    )
    assert result.extension_status == "open"
    assert result.apply_from == date(2026, 10, 15)


def test_closing_soon_within_thirty_days() -> None:
    result = assess_deadlines(
        expiry=date(2027, 1, 10), today=date(2026, 12, 11), policy=POLICY
    )
    assert result.days_remaining == 30
    assert result.extension_status == "closing_soon"


def test_urgent_within_seven_days() -> None:
    result = assess_deadlines(
        expiry=date(2026, 12, 15), today=date(2026, 12, 11), policy=POLICY
    )
    assert result.extension_status == "urgent"


def test_expired() -> None:
    result = assess_deadlines(
        expiry=date(2026, 12, 1), today=date(2026, 12, 11), policy=POLICY
    )
    assert result.days_remaining == -10
    assert result.extension_status == "expired"


def test_report_deadline_is_fifteen_days() -> None:
    result = assess_deadlines(
        expiry=date(2027, 6, 30),
        today=date(2026, 12, 11),
        report_change_date=date(2026, 12, 1),
        policy=POLICY,
    )
    assert result.report is not None
    assert result.report.deadline == date(2026, 12, 16)
    assert result.report.days_left == 5
    assert result.report.status == "open"


def test_report_overdue() -> None:
    result = assess_deadlines(
        expiry=date(2027, 6, 30),
        today=date(2026, 12, 11),
        report_change_date=date(2026, 11, 1),
        policy=POLICY,
    )
    assert result.report is not None
    assert result.report.status == "overdue"


def test_checkpoints_are_sorted() -> None:
    result = assess_deadlines(
        expiry=date(2027, 6, 30),
        today=date(2026, 12, 11),
        report_change_date=date(2026, 12, 1),
        policy=POLICY,
    )
    dates = [checkpoint.date for checkpoint in result.checkpoints]
    assert dates == sorted(dates)
    assert {item.code for item in result.checkpoints} == {
        "extension_window_start",
        "visa_expiry",
        "employment_change_report",
    }
