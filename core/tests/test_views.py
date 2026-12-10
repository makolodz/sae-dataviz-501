from unittest import mock

import pytest
from django.db.utils import OperationalError
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db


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
