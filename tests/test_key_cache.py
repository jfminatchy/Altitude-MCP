"""plane-plus : validation des clés d'API en mode HTTP (mémoire et limite de débit)."""

import asyncio

import httpx
import pytest

from plane_mcp.auth.plane_header_auth_provider import PlaneHeaderAuthProvider
from plane_mcp.plus import key_cache


class _FakeClient:
    """Remplace httpx.AsyncClient : renvoie les statuts de `statuses` dans l'ordre et compte les appels."""

    calls = 0
    statuses: list[int] = []

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def get(self, url, headers=None):
        type(self).calls += 1
        return httpx.Response(type(self).statuses.pop(0), request=httpx.Request("GET", url))


@pytest.fixture
def fake_api(monkeypatch):
    key_cache.clear()
    _FakeClient.calls = 0
    _FakeClient.statuses = []
    monkeypatch.setattr(httpx, "AsyncClient", _FakeClient)
    monkeypatch.setenv("PLANE_BASE_URL", "http://api.test")
    monkeypatch.delenv("PLANE_API_KEY_CACHE_SECONDS", raising=False)
    monkeypatch.delenv("PLANE_API_KEY_GRACE_SECONDS", raising=False)
    yield _FakeClient
    key_cache.clear()


def _validate(token="plane_api_test"):
    return asyncio.run(PlaneHeaderAuthProvider()._validate_api_key(token))


def test_cle_validee_une_seule_fois_pendant_la_duree_de_memoire(fake_api):
    fake_api.statuses = [200]
    assert _validate() is True
    assert _validate() is True
    assert _validate() is True
    assert fake_api.calls == 1


def test_memoire_desactivee_par_zero(fake_api, monkeypatch):
    monkeypatch.setenv("PLANE_API_KEY_CACHE_SECONDS", "0")
    fake_api.statuses = [200, 200]
    assert _validate() is True
    assert _validate() is True
    assert fake_api.calls == 2


def test_429_sur_une_cle_deja_validee_est_accepte(fake_api, monkeypatch):
    monkeypatch.setenv("PLANE_API_KEY_CACHE_SECONDS", "0")
    fake_api.statuses = [200, 429]
    assert _validate() is True
    assert _validate() is True


def test_429_avant_toute_validation_est_refuse(fake_api):
    fake_api.statuses = [429]
    assert _validate() is False


def test_429_au_dela_du_delai_de_grace_est_refuse(fake_api, monkeypatch):
    monkeypatch.setenv("PLANE_API_KEY_CACHE_SECONDS", "0")
    monkeypatch.setenv("PLANE_API_KEY_GRACE_SECONDS", "0")
    fake_api.statuses = [200, 429]
    assert _validate() is True
    assert _validate() is False


def test_cle_refusee_par_l_api_est_oubliee(fake_api, monkeypatch):
    monkeypatch.setenv("PLANE_API_KEY_CACHE_SECONDS", "0")
    fake_api.statuses = [200, 401, 429]
    assert _validate() is True
    assert _validate() is False  # clé révoquée
    assert _validate() is False  # le 429 suivant ne la réhabilite pas


def test_cles_distinctes(fake_api):
    fake_api.statuses = [200, 401]
    assert _validate("plane_api_a") is True
    assert _validate("plane_api_b") is False


def test_aucune_cle_en_clair_en_memoire(fake_api):
    fake_api.statuses = [200]
    _validate("plane_api_secret")
    assert all("plane_api_secret" not in k for k in key_cache._validated)
