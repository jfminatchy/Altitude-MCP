"""Appels aux routes api/plus/... du fork plane-plus, avec la connexion de l'outil."""

from __future__ import annotations

from typing import Any

import httpx

from plane_mcp.client import get_plane_client_context


class PlusError(Exception):
    """Refus ou erreur du serveur plane-plus : le message est rendu tel quel à l'agent."""


def workspace_slug() -> str:
    return get_plane_client_context().workspace_slug


def plus_request(method: str, path: str, *, json: Any = None, params: dict[str, Any] | None = None) -> Any:
    """`path` commence par /api/plus/. Clé d'API obligatoire (pas de jeton OAuth côté plane-plus)."""
    client, _ = get_plane_client_context()
    config = client.config
    if not config.api_key:
        raise PlusError("Les outils plane-plus demandent une clé d'API Plane (PLANE_API_KEY ou en-tête x-api-key).")
    response = httpx.request(
        method,
        config.api_root + path,  # origine sans le suffixe /api/v1 que le SDK ajoute à base_path
        headers={"X-API-Key": config.api_key},
        json=json,
        params=params,
        timeout=30,
    )
    if response.status_code >= 400:
        try:
            detail = response.json().get("error") or response.json()
        except ValueError:
            detail = response.text[:300]
        raise PlusError(f"plane-plus a refusé ({response.status_code}) : {detail}")
    return response.json() if response.content else None
