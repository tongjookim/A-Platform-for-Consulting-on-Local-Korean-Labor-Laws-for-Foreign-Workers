from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app

ADMIN_HEADERS = {"X-Admin-Key": "test-admin-key"}


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def test_health(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["visaCount"] >= 9
    assert body["rulePackVersions"]


def test_list_visas(client: TestClient) -> None:
    response = client.get("/api/v1/rules/visas")
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()}
    assert "E-9" in codes


def test_visa_detail(client: TestClient) -> None:
    response = client.get("/api/v1/rules/visas/e-9")
    assert response.status_code == 200
    body = response.json()
    assert body["dataVersion"]["packVersion"]
    assert len(body["industryRules"]) == 20


def test_visa_detail_not_found(client: TestClient) -> None:
    assert client.get("/api/v1/rules/visas/Z-9").status_code == 404


def test_check_rule_allowed(client: TestClient) -> None:
    response = client.post(
        "/api/v1/rules/check",
        json={"visaCode": "E-9", "industryCode": "A01", "employmentType": "full_time"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "allowed"
    assert body["reasons"][0]["ko"]


def test_check_rule_validation_error(client: TestClient) -> None:
    response = client.post(
        "/api/v1/rules/check",
        json={"visaCode": "E-9", "industryCode": "A01", "weeklyHours": 200},
    )
    assert response.status_code == 422


def test_deadline_assess(client: TestClient) -> None:
    response = client.post(
        "/api/v1/deadlines/assess",
        json={"visaExpiryDate": "2027-06-30", "employmentChangeDate": "2026-12-01"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["applyFrom"] == "2027-02-28"
    assert body["report"]["deadline"] == "2026-12-16"


def test_sources_catalog(client: TestClient) -> None:
    response = client.get("/api/v1/meta/sources")
    assert response.status_code == 200
    ids = {item["id"] for item in response.json()["items"]}
    assert {"1345", "1350", "hikorea"} <= ids


def test_consultation_requires_consent(client: TestClient) -> None:
    response = client.post(
        "/api/v1/consultations",
        json={
            "locale": "ko",
            "category": "wage",
            "message": "임금이 3개월째 지급되지 않았습니다.",
            "consentGiven": False,
        },
    )
    assert response.status_code == 422


def test_consultation_encrypted_roundtrip(client: TestClient) -> None:
    message = "임금이 3개월째 지급되지 않았습니다. 도움이 필요합니다."
    contact = "010-0000-0000"
    created = client.post(
        "/api/v1/consultations",
        json={
            "locale": "ko",
            "visaCode": "E-9",
            "category": "wage",
            "message": message,
            "contact": contact,
            "consentGiven": True,
        },
    )
    assert created.status_code == 201
    consultation_id = created.json()["id"]

    listing = client.get("/api/v1/consultations", headers=ADMIN_HEADERS)
    assert listing.status_code == 200
    assert any(item["id"] == consultation_id for item in listing.json())

    detail = client.get(f"/api/v1/consultations/{consultation_id}", headers=ADMIN_HEADERS)
    assert detail.status_code == 200
    assert detail.json()["message"] == message
    assert detail.json()["contact"] == contact


def test_admin_list_requires_key(client: TestClient) -> None:
    assert client.get("/api/v1/consultations").status_code == 401
