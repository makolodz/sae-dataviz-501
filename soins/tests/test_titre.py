import pytest
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_home_title_names_the_project(client: Client) -> None:
    html = client.get(reverse("soins:accueil")).content.decode()
    assert "<title>Sans assurance : l'atlas de l'accès aux soins aux États-Unis</title>" in html


def test_inner_page_title_ends_with_project_name(client: Client) -> None:
    html = client.get(reverse("soins:methodologie")).content.decode()
    assert "<title>Méthodologie · Sans assurance</title>" in html
    assert 'class="logo"' in html and "Sans assurance" in html
