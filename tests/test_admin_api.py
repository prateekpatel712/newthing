"""Admin API tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from gym_schemas import EXAMPLE_OFFER


def test_admin_readonly_can_list_leads(admin_app: TestClient) -> None:
    """Readonly users should be able to view lead data."""

    response = admin_app.get(
        "/v1/leads",
        headers={
            "Authorization": "Bearer admin-secret",
            "X-Role": "readonly",
        },
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_admin_write_requires_manager_or_owner(admin_app: TestClient) -> None:
    """Readonly users should not be able to update offers."""

    response = admin_app.put(
        "/v1/offers",
        headers={
            "Authorization": "Bearer admin-secret",
            "X-Role": "readonly",
        },
        json=EXAMPLE_OFFER.model_dump(mode="json"),
    )
    assert response.status_code == 401


def test_admin_manager_can_update_offer(admin_app: TestClient) -> None:
    """Managers should be able to update offers."""

    response = admin_app.put(
        "/v1/offers",
        headers={
            "Authorization": "Bearer admin-secret",
            "X-Role": "manager",
        },
        json=EXAMPLE_OFFER.model_dump(mode="json"),
    )
    assert response.status_code == 200
    assert response.json()["offer_id"] == EXAMPLE_OFFER.offer_id
