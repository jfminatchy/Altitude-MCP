# plane-plus-mcp : modifications du serveur MCP officiel

Fork de makeplane/plane-mcp-server (tag v0.3.7, remote `upstream`), branche `plus`.
Il va avec le fork plane-plus (`~/apps/plane-plus`).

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
| M3 | `tests/tools/test_conformance.py`, `tests/test_docs.py` | Les outils plane-plus suivent le catalogue officiel ; plafond de 4 outils `plus_*` et budget de description séparé (26 000 caractères, relevé à la fusion des lots 7 et 9 puis des lots 10 à 12) ; documentation dans `plane_mcp/plus/README.md` au lieu du README officiel |
| M4 | `tests/tools/test_dispatch.py` | Une ligne `SAMPLES` pour le paramètre `data` des actions `database_*` (lot 12) |

## Essai contre une instance plane-plus

```bash
export PLANE_API_KEY=<clé> PLANE_BASE_URL=http://localhost:8000 PLANE_WORKSPACE_SLUG=demo
uv run python scripts/plus_smoke.py plus_cycle '{"action": "list_active"}'
```
