from unittest import mock

import pytest
from django.db.utils import OperationalError
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_index_renders(client: Client) -> None:
    response = client.get(reverse("core:index"))
    assert response.status_code == 200
    assert b"SAE Dataviz 501" in response.content


def test_index_rejects_post(client: Client) -> None:
    assert client.post(reverse("core:index")).status_code == 405


def test_healthz_ok(client: Client) -> None:
    response = client.get(reverse("core:healthz"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_healthz_reports_database_failure(client: Client) -> None:
    with mock.patch("core.views.connection.cursor", side_effect=OperationalError):
        response = client.get(reverse("core:healthz"))
    assert response.status_code == 503
    assert response.json()["status"] == "error"


def test_healthz_reports_data_failure(client: Client) -> None:
    with mock.patch("core.views.get_store", side_effect=FileNotFoundError):
        response = client.get(reverse("core:healthz"))
    assert response.status_code == 503
    assert response.json() == {"status": "error", "data": "unavailable"}


def test_admin_hidden_when_not_debug(client: Client) -> None:
    assert client.get("/admin/").status_code == 404
