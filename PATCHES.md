# Altitude-MCP : modifications du serveur MCP officiel

Fork de makeplane/plane-mcp-server (tag v0.3.7, remote `upstream`), branche `main` du dépôt `jfminatchy/Altitude-MCP`.
Il va avec [Altitude](https://github.com/jfminatchy/Altitude).

## Principe

- Fonctionnalité déjà couverte par le SDK `plane-sdk` (et donc par un outil officiel) :
  le serveur plane-plus sert la **même route et le même format** ; l'outil officiel
  marche tel quel, rien à ajouter ici.
- Fonctionnalité propre à plane-plus : une action dans l'un des **4 outils regroupés** (`plus_cycle`, `plus_wiki`, `plus_work`, `plus_project`, fichier `plane_mcp/plus/<outil>.py`, voir `plane_mcp/plus/README.md`)
  (mêmes conventions que `plane_mcp/tools/` : NAME, TITLE, ACTIONS, LEGACY, register),
  ajouté à `PLUS_RESOURCES` dans `plane_mcp/plus/__init__.py`. Il appelle
  `api/plus/...` avec `plus_request` (clé d'API obligatoire).

## Modifications du code officiel

| # | Fichier | Ce qui change |
|---|---|---|
| M1 | `plane_mcp/tools/registry.py` | 4 lignes après `RESOURCES` : `RESOURCES = RESOURCES + PLUS_RESOURCES` |
| M2 | `tests/tools/conftest.py` | fixture `spy` : remplace `plus_request` des modules plus par un enregistreur (sans réseau) |
| M3 | `tests/tools/test_conformance.py`, `tests/test_docs.py` | Les outils plane-plus suivent le catalogue officiel ; plafond de 4 outils `plus_*` et budget de description séparé (26 000 caractères, relevé à la fusion des lots 7 et 9 puis des lots 10 à 12) ; documentation dans `plane_mcp/plus/README.md` au lieu du README officiel ; `test_docs.py` vérifie aussi que l'écriture d'un diagramme Mermaid est documentée (`test_mermaid_diagrams_are_documented_for_assistants`) |
| M4 | `tests/tools/test_dispatch.py` | Une ligne `SAMPLES` pour le paramètre `data` des actions `database_*` (lot 12) |
| M5 | `tests/test_docs.py` | Le nombre d'outils et d'opérations est cherché en français (« outils officiels », « opérations ») dans le README d'Altitude-MCP |
| M6 | `pyproject.toml`, `uv.lock` | Paquet `altitude-mcp`, commande `altitude-mcp` (la commande `plane-mcp-server` reste) |
| M7 | `README.md` | Remplacé par celui d'Altitude-MCP ; le README des outils officiels (`plane_mcp/tools/README.md`) est intact |
| M8 | `plane_mcp/auth/plane_header_auth_provider.py` | Validation de la clé d'en-tête par `plane_mcp/plus/key_cache.py` : pas de revalidation pendant `PLANE_API_KEY_CACHE_SECONDS` (300 s), un 429 sur une clé déjà validée est accepté au lieu de renvoyer « 401 invalid_token », une clé refusée (401/403) est oubliée |
| M9 | `plane_mcp/tools/intake.py`, `tests/tools/test_intake.py` | Action `update` : toujours `client.intake.update()` (PATCH de `intake-issues/<id>/`, qui prend `status`, `snoozed_till`, `duplicate_to`). `update_status()` du SDK vise `intake-issues/<id>/status`, route absente de l'API de Plane 1.5.1 : accepter, refuser, reporter ou marquer en doublon renvoyait 404 (ALT-39) |

## Essai contre une instance plane-plus

```bash
export PLANE_API_KEY=<clé> PLANE_BASE_URL=http://localhost:8000 PLANE_WORKSPACE_SLUG=demo
uv run python scripts/plus_smoke.py plus_cycle '{"action": "list_active"}'
```

## Monter de version

```bash
git fetch upstream --tags
git merge vX.Y.Z      # branche publique : fusion, jamais de rebase
# conflits possibles : lignes M1 à M7 ; README.md et uv.lock : garder les nôtres puis relancer `uv lock`
uv run pytest -q
```

Le push sur `main` lance `.github/workflows/altitude-mcp-image.yml` : tests, puis image `ghcr.io/jfminatchy/altitude-mcp` (amd64 et arm64).
