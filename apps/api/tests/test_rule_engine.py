from __future__ import annotations

import pytest

from app.core.config import DATA_DIR
from app.domain.rule_engine import RuleRepository, UnknownVisaError


@pytest.fixture(scope="module")
def repository() -> RuleRepository:
    return RuleRepository(DATA_DIR / "rules")


def test_loads_all_visa_packs(repository: RuleRepository) -> None:
    assert {"E-9", "E-7", "F-2", "F-4", "F-5", "F-6", "H-2", "D-2", "D-4"} <= set(
        repository.visas
    )
    assert len(repository.catalog) == 20


def test_e9_manufacturing_is_allowed(repository: RuleRepository) -> None:
    result = repository.evaluate("E-9", "A01")
    assert result.decision == "allowed"
    assert result.reasons[0].ko


def test_lowercase_visa_code_is_normalized(repository: RuleRepository) -> None:
    assert repository.evaluate("e-9", "A01").visa.code == "E-9"


def test_e9_it_is_restricted(repository: RuleRepository) -> None:
    result = repository.evaluate("E-9", "A09")
    assert result.decision == "restricted"
    assert result.required_actions


def test_e9_part_time_is_restricted(repository: RuleRepository) -> None:
    result = repository.evaluate("E-9", "A01", employment_type="part_time", weekly_hours=10)
    assert result.decision == "restricted"


def test_d2_part_time_requires_permit(repository: RuleRepository) -> None:
    result = repository.evaluate("D-2", "A05", employment_type="part_time", weekly_hours=20)
    assert result.decision == "conditional"
    assert any("허가" in reason.ko for reason in result.reasons)


def test_d2_part_time_over_limit_is_conditional(repository: RuleRepository) -> None:
    result = repository.evaluate("D-2", "A05", employment_type="part_time", weekly_hours=30)
    assert result.decision == "conditional"
    assert any("초과" in reason.ko for reason in result.reasons)


def test_f5_public_sector_is_restricted(repository: RuleRepository) -> None:
    assert repository.evaluate("F-5", "A18").decision == "restricted"


def test_unknown_visa_raises(repository: RuleRepository) -> None:
    with pytest.raises(UnknownVisaError):
        repository.evaluate("Z-9", "A01")


def test_unknown_industry_raises(repository: RuleRepository) -> None:
    with pytest.raises(KeyError):
        repository.evaluate("E-9", "Z99")


def test_status_counts_cover_catalog(repository: RuleRepository) -> None:
    counts = repository.status_counts("E-9")
    assert sum(counts.values()) == len(repository.catalog)
