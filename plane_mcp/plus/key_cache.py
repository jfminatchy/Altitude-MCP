"""Mémoire des clés d'API déjà validées, pour le mode HTTP avec clé dans l'en-tête.

Sans elle, chaque requête MCP revalide la clé auprès de l'API (`/api/v1/users/me/`) :
une requête de plus par appel d'outil, prise sur la limite de la clé. Quand cette
limite est atteinte, l'API répond 429 et le serveur renvoyait « 401 invalid_token »,
que les clients lisent comme une clé révoquée.

- Une clé validée n'est pas revérifiée pendant `PLANE_API_KEY_CACHE_SECONDS`
  (300 s par défaut ; 0 désactive la mémoire).
- Si l'API répond 429 pendant la validation d'une clé déjà validée dans les
  `PLANE_API_KEY_GRACE_SECONDS` précédentes (24 h par défaut), la clé est acceptée :
  la limite de débit ne dit rien de la validité de la clé. Chaque appel d'outil
  passe de toute façon par l'API, qui vérifie la clé à chaque requête.

Les clés ne sont pas conservées en clair : seule leur empreinte SHA-256 est gardée.
"""

import hashlib
import os
import time

DEFAULT_CACHE_SECONDS = 300
DEFAULT_GRACE_SECONDS = 86400

# empreinte de la clé -> instant (time.monotonic) de la dernière validation réussie
_validated: dict[str, float] = {}


def _seconds(name: str, default: int) -> int:
    try:
        return max(0, int(os.getenv(name, default)))
    except ValueError:
        return default


def _fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def is_fresh(token: str) -> bool:
    """La clé a été validée il y a moins de `PLANE_API_KEY_CACHE_SECONDS`."""
    ttl = _seconds("PLANE_API_KEY_CACHE_SECONDS", DEFAULT_CACHE_SECONDS)
    seen = _validated.get(_fingerprint(token))
    return ttl > 0 and seen is not None and time.monotonic() - seen < ttl


def known_good(token: str) -> bool:
    """La clé a été validée il y a moins de `PLANE_API_KEY_GRACE_SECONDS`."""
    grace = _seconds("PLANE_API_KEY_GRACE_SECONDS", DEFAULT_GRACE_SECONDS)
    seen = _validated.get(_fingerprint(token))
    return seen is not None and time.monotonic() - seen < grace


def remember(token: str) -> None:
    _validated[_fingerprint(token)] = time.monotonic()


def forget(token: str) -> None:
    """À appeler quand l'API refuse la clé (401/403) : elle n'est plus considérée comme valide."""
    _validated.pop(_fingerprint(token), None)


def clear() -> None:
    _validated.clear()
