"""plane-plus : outils MCP des fonctionnalités ajoutées par le fork plane-plus.

Chaque module expose NAME, TITLE, ACTIONS, LEGACY et register(mcp), comme ceux de
plane_mcp/tools. Ils appellent les routes api/plus/... du fork avec la clé d'API.
Les fonctionnalités que le SDK plane-sdk couvre déjà passent par les outils
officiels (le fork sert les mêmes routes) : rien à ajouter ici pour elles.
"""

from __future__ import annotations

from types import ModuleType

from plane_mcp.plus import plus_cycle, plus_project, plus_wiki, plus_work

PLUS_RESOURCES: tuple[ModuleType, ...] = (plus_cycle, plus_wiki, plus_work, plus_project)
