<p align="center">
  <img src="docs/assets/altitude-mcp-banner.svg" alt="Altitude-MCP — votre gestion de projet, pilotée par vos assistants IA" width="100%">
</p>

<p align="center">
  <a href="https://github.com/jfminatchy/Altitude-MCP/actions/workflows/altitude-mcp-image.yml"><img src="https://img.shields.io/github/actions/workflow/status/jfminatchy/Altitude-MCP/altitude-mcp-image.yml?branch=main&label=tests%20et%20image&logo=github&style=flat-square" alt="Tests et image"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-0EA5E9?style=flat-square" alt="Licence MIT"></a>
  <a href="https://github.com/makeplane/plane-mcp-server/releases/tag/v0.3.7"><img src="https://img.shields.io/badge/bas%C3%A9%20sur-plane--mcp--server%200.3.7-4F46E5?style=flat-square" alt="Basé sur plane-mcp-server 0.3.7"></a>
  <a href="https://github.com/jfminatchy/Altitude"><img src="https://img.shields.io/badge/pour-Altitude-0C4A6E?style=flat-square" alt="Pour Altitude"></a>
  <img src="https://img.shields.io/badge/outils-37-8B5CF6?style=flat-square" alt="37 outils">
  <img src="https://img.shields.io/badge/tests-1%20979%20r%C3%A9ussis-22C55E?style=flat-square" alt="1 979 tests réussis">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white&style=flat-square" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/FastMCP-3-111827?style=flat-square" alt="FastMCP 3">
  <img src="https://img.shields.io/badge/MCP-stdio%20%C2%B7%20HTTP-6366F1?style=flat-square" alt="stdio et HTTP">
  <img src="https://img.shields.io/badge/ghcr.io-altitude--mcp-2496ED?logo=docker&logoColor=white&style=flat-square" alt="Image Docker">
</p>

<p align="center">
  <a href="#-démarrage-rapide"><b>Démarrage rapide</b></a> ·
  <a href="#-les-outils"><b>Outils</b></a> ·
  <a href="#️-configuration"><b>Configuration</b></a> ·
  <a href="#-développement"><b>Développement</b></a> ·
  <a href="https://github.com/jfminatchy/Altitude"><b>Altitude</b></a>
</p>

---

**Altitude-MCP** est le serveur [Model Context Protocol](https://modelcontextprotocol.io) d'[Altitude](https://github.com/jfminatchy/Altitude), la distribution auto-hébergée de Plane enrichie des fonctionnalités des offres payantes. Il donne à un assistant IA (Claude, Cursor, VS Code, ChatGPT…) les outils pour lire et gérer les projets, les tâches, les cycles, le wiki, les feuilles de temps, les clients ou les tableaux de bord.

Il reprend le serveur officiel [`plane-mcp-server`](https://github.com/makeplane/plane-mcp-server) et lui ajoute 4 outils regroupés pour les fonctionnalités propres à Altitude :

- **33 outils officiels**, un par ressource de Plane, qui couvrent 233 opérations. Ils marchent tels quels avec Altitude, qui sert les mêmes routes que le SDK `plane-sdk` ;
- **4 outils Altitude** : `plus_cycle`, `plus_wiki`, `plus_work` et `plus_project`, avec 117 actions ;
- **37 outils en tout**, sous le plafond de 40 outils de la plupart des clients MCP ;
- en local par **stdio**, ou hébergé en **HTTP** avec une clé d'API.

> [!TIP]
> Les outils officiels fonctionnent aussi avec un Plane d'origine. Les outils `plus_*`, eux, ont besoin d'une instance Altitude.

## 🚀 Démarrage rapide

Créez une clé d'API dans Altitude : **Paramètres de l'espace de travail → Jetons d'API**.

### Dans votre client MCP (stdio)

```json
{
  "mcpServers": {
    "altitude": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/jfminatchy/Altitude-MCP", "altitude-mcp", "stdio"],
      "env": {
        "PLANE_API_KEY": "<votre-clé>",
        "PLANE_WORKSPACE_SLUG": "<votre-espace>",
        "PLANE_BASE_URL": "https://altitude.example.com"
      }
    }
  }
}
```

`uvx` télécharge et lance le serveur sans installation préalable. Il faut Python 3.11 ou plus récent.

<details>
<summary><b>Claude Code</b></summary>

```bash
claude mcp add altitude \
  -e PLANE_API_KEY=<votre-clé> -e PLANE_WORKSPACE_SLUG=<votre-espace> -e PLANE_BASE_URL=https://altitude.example.com \
  -- uvx --from git+https://github.com/jfminatchy/Altitude-MCP altitude-mcp stdio
```
</details>

### Hébergé (HTTP, image Docker)

```bash
docker run -d --name altitude-mcp -p 8211:8211 \
  -e PLANE_BASE_URL=https://altitude.example.com \
  -e PLANE_OAUTH_PROVIDER_CLIENT_ID=unused \
  -e PLANE_OAUTH_PROVIDER_CLIENT_SECRET=unused \
  -e PLANE_OAUTH_PROVIDER_BASE_URL=https://mcp.example.com \
  ghcr.io/jfminatchy/altitude-mcp:latest
```

Les clients se connectent à `https://mcp.example.com/http/api-key/mcp` avec deux en-têtes :

| En-tête | Valeur |
| --- | --- |
| `Authorization` | `Bearer <clé d'API>` |
| `X-Workspace-slug` | `<votre-espace>` |

```json
{
  "mcpServers": {
    "altitude": {
      "command": "npx",
      "args": ["mcp-remote@latest", "https://mcp.example.com/http/api-key/mcp"],
      "headers": { "Authorization": "Bearer <clé d'API>", "X-Workspace-slug": "<votre-espace>" }
    }
  }
}
```

> [!NOTE]
> Le mode HTTP démarre aussi le transport OAuth du serveur officiel (`/http/mcp`). Il exige donc les trois variables `PLANE_OAUTH_PROVIDER_*`, même si vous n'utilisez que les clés d'API. Des valeurs fictives suffisent, comme dans l'exemple. Pour activer réellement l'OAuth, créez une application OAuth dans Altitude et renseignez ses vrais identifiants.

## 🧰 Les outils

Chaque outil prend un paramètre `action` qui choisit l'opération. Sa description liste ses actions et leurs paramètres : le catalogue se documente lui-même au moment de l'appel.

```python
plus_cycle(action="list_active")
plus_work(action="timesheet_week")
plus_wiki(action="search", query="procédure de sauvegarde")
workitem(action="list", project_id=..., pql='state__group = "started" AND priority = "urgent"')
```

### Outils Altitude

| Outil | Domaine | Exemples d'actions |
| --- | --- | --- |
| 🔁 `plus_cycle` | Cycles | cycles en cours de l'espace, démarrage et arrêt, avancement jour par jour, réglages de report et de planification |
| 📚 `plus_wiki` | Wiki, éditeur, recherche, bases de données | arborescence, déplacement, partage, versions (comparer, restaurer), recherche, statistiques, exports, bases de données dans les pages |
| 🧩 `plus_work` | Tâches | modèles, tâches récurrentes, temps passé et feuilles de temps, validation, exports, modifications en masse, dépendances |
| 🗂️ `plus_project` | Projets et espace | états de projet, vues d'ensemble, mises à jour, jalons, formulaires de demande, clients, équipes, journal d'audit, automatisations, GitHub |

Liste complète des actions : [`plane_mcp/plus/README.md`](plane_mcp/plus/README.md).

### Outils officiels

`workitem`, `project`, `cycle`, `module`, `page`, `state`, `label`, `member`, `intake`, `initiative`, `dashboard`, `release`, `customer`, `template`, `collection`, `work_log`, `milestone`… La liste complète est dans [`plane_mcp/tools/README.md`](plane_mcp/tools/README.md).

Les recherches de tâches acceptent le **PQL**, le langage de requête de Plane. L'outil `get_pql_reference` en donne la syntaxe complète.

## ⚙️ Configuration

### Connexion

| Variable | Utile pour | Rôle |
| --- | --- | --- |
| `PLANE_API_KEY` | stdio | Clé d'API |
| `PLANE_WORKSPACE_SLUG` | stdio | Espace de travail visé |
| `PLANE_BASE_URL` | stdio et HTTP | Adresse d'Altitude (par défaut `https://api.plane.so`) |
| `PLANE_INTERNAL_BASE_URL` | HTTP | Adresse interne d'Altitude pour les appels de serveur à serveur ; prioritaire sur `PLANE_BASE_URL` |

### Hébergement du serveur

| Variable | Rôle |
| --- | --- |
| `PLANE_OAUTH_PROVIDER_*` | Identifiants et adresse publique de l'application OAuth (obligatoires en HTTP, voir plus haut) |
| `REDIS_URL` ou `REDIS_HOST` / `REDIS_PORT` | Stockage des jetons OAuth (en mémoire à défaut) |
| `MCP_PATH_PREFIX` | Préfixe des routes HTTP derrière un proxy : `/mcp` sert `/mcp/http/api-key/mcp` |
| `LOG_USER_INFO` | `true` ajoute le nom affiché aux journaux (donnée personnelle) |

## 🏗️ Comment le fork reste à jour

```mermaid
flowchart LR
    U["plane-mcp-server<br/>(amont, MIT)"] -->|"git merge vX.Y.Z"| M["Altitude-MCP"]
    subgraph M2["Ajouts d'Altitude"]
        P["plane_mcp/plus/<br/>4 outils regroupés"]
        R["registry.py<br/>RESOURCES + PLUS_RESOURCES"]
    end
    M --- M2
    P -->|"X-API-Key · /api/plus/…"| A[("Altitude")]
    O["33 outils officiels"] -->|"routes du SDK plane-sdk"| A
```

Tout le code d'Altitude est dans `plane_mcp/plus/`. Le code officiel n'est modifié qu'à quelques endroits, listés dans [`PATCHES.md`](PATCHES.md) : l'enregistrement des outils et l'adaptation des tests.

## 🧪 Développement

```bash
git clone https://github.com/jfminatchy/Altitude-MCP && cd Altitude-MCP
uv sync --extra dev
uv run pytest -q                      # 1 979 tests, sans réseau ni identifiants
uv run ruff check plane_mcp/ tests/
```

Essai réel contre une instance Altitude :

```bash
export PLANE_API_KEY=<clé> PLANE_BASE_URL=http://localhost:8000 PLANE_WORKSPACE_SLUG=demo
uv run python scripts/plus_smoke.py plus_cycle '{"action": "list_active"}'
```

| Chemin | Contenu |
| --- | --- |
| `plane_mcp/plus/` | outils Altitude (`plus_cycle.py`, `plus_wiki.py`, `plus_work.py`, `plus_project.py`) et `plus_request` |
| `plane_mcp/tools/` | outils officiels, un module par ressource |
| `plane_mcp/toolkit/` | briques communes (actions, validation, descriptions) |
| `plane_mcp/server.py` | une fabrique par transport |
| `scripts/plus_smoke.py` | appel réel d'un outil contre une instance |

## 📜 Licence et crédits

- Distribué sous licence **[MIT](LICENSE)**, comme le serveur d'origine, dont la notice de copyright est conservée.
- Le socle est l'œuvre de [Plane Software, Inc. et de ses contributeurs](https://github.com/makeplane/plane-mcp-server). Altitude-MCP n'est ni affilié à Plane Software, Inc., ni soutenu par elle.
- Va avec [Altitude](https://github.com/jfminatchy/Altitude) (AGPL-3.0).

<p align="center">
  <img src="docs/assets/altitude-icon.svg" alt="" width="48"><br>
  <sub>Si Altitude-MCP vous est utile, une ⭐ aide d'autres équipes à le trouver.</sub>
</p>
