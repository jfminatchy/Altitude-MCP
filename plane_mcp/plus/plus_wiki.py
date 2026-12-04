"""plane-plus lots 6, 7 et 8 : ce que les outils officiels `page` et `collection` ne couvrent pas.

Les pages d'espace (wiki), leurs sous-pages à la création et les collections passent par les
outils officiels : le fork sert les routes du SDK (api/v1/workspaces/<slug>/pages/ et
collections/). Cet outil ajoute le déplacement d'une page sous une autre, l'arborescence,
le fil d'Ariane et le partage d'une page avec des personnes précises.

Lot 7 : historique des versions (liste, contenu, comparaison, restauration par le serveur temps
réel) et diagrammes Draw.io d'une page. Les liens page ↔ tâche passent par l'outil officiel `page`
(list_workitem_pages, attach_to_workitem, detach_from_workitem), servis par le fork.

Lot 8 : recherche plein texte dans le contenu des pages (wiki et projets), statistiques de
consultation d'une page et de l'espace, export de pages (Markdown, HTML, PDF en zip) par la file
d'export du lot 3 (suivi et téléchargement : actions `export_status` / `export_download` de plus_work).

Lot 12 : bases de données dans les pages (actions database_*) : un tableau typé rattaché à une page,
avec les droits de la page ; colonnes, lignes, vue (tri, filtres, colonnes), import / export CSV.

Diagrammes Mermaid : pas d'action, le source s'écrit dans le contenu de la page (outil `page`) en
bloc de code `language-mermaid` ; la description de l'outil le rappelle.
"""

from __future__ import annotations

import json
from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, needs, one_of

NAME = "plus_wiki"
TITLE = "Wiki tree, shares, versions, search, stats, exports (plane-plus)"

MEMBER_ACCESS = ("view", "comment", "edit")
SCOPES = ("all", "wiki", "projects")
EXPORT_SCOPES = ("page", "collection", "project", "wiki")
EXPORT_FORMATS = ("md", "html", "pdf")
# « workitem » : vocabulaire du MCP ; le serveur l'accepte comme le type work_item.
DB_TYPES = ("text", "number", "date", "checkbox", "select", "multi_select", "person", "workitem", "url")

ACTIONS = (
    Action("tree", (), ("archived",), note="wiki pages you can open, with parent_id and collection_id", read=True),
    Action("project_tree", ("project_id",), note="a project's pages including sub-pages", read=True),
    Action("shared_with_me", (), note="pages other people shared with you", read=True),
    Action("children", ("page_id",), read=True),
    Action("breadcrumb", ("page_id",), note="ancestors, root first", read=True),
    Action("move", ("page_id",), ("parent_id",), note="nests the page under parent_id; omit it for the top level"),
    Action("list_shares", ("page_id",), read=True),
    Action("share", ("page_id", "user_id", "member_access"), note="adds or updates a share"),
    Action("unshare", ("page_id", "share_id"), note="share_id comes from list_shares", destructive=True),
    Action("version_list", ("page_id",), note="saved versions, newest first, with author", read=True),
    Action("version_get", ("page_id", "version_id"), note="a version's HTML", read=True),
    Action(
        "version_compare",
        ("page_id", "version_id"),
        ("against_version_id",),
        note="block diff from the version to the current page (or to against_version_id)",
        read=True,
    ),
    Action(
        "version_restore",
        ("page_id", "version_id"),
        note="live editors get it at once; the previous content stays in the history",
    ),
    Action("diagram_list", ("page_id",), note="Draw.io diagram revisions, in_page marks the shown ones", read=True),
    Action("diagram_get", ("diagram_id",), note="a diagram revision with its draw.io XML", read=True),
    # Lot 8
    Action("search", ("query",), ("scope", "project_id", "archived"), note="full text, ranked, highlighted", read=True),
    Action("page_stats", ("page_id",), ("days",), note="views per day, readers, contributors", read=True),
    Action("space_stats", (), ("days", "orphan_days", "scope", "project_id"), note="most read, orphans", read=True),
    Action(
        "export_pages",
        ("export_scope", "export_format"),
        ("page_id", "collection_id", "project_id", "skip_children", "archived"),
        note="zip queued; then plus_work export_status/export_download",
    ),
    # Lot 12
    Action("database_list", ("page_id",), note="databases of a page", read=True),
    Action("database_get", ("database_id",), note="columns, rows, view", read=True),
    Action("database_create", ("page_id",), ("data",)),
    Action("database_update", ("database_id", "data")),
    Action("database_delete", ("database_id",), destructive=True),
    Action("database_column", ("database_id", "data"), ("item_id",), note="adds, or updates item_id"),
    Action("database_column_delete", ("database_id", "item_id"), destructive=True),
    Action("database_row", ("database_id", "data"), ("item_id",), note="adds, or updates item_id"),
    Action("database_row_delete", ("database_id", "item_id"), destructive=True),
    Action("database_export", ("database_id",), note="CSV text", read=True),
    Action("database_import", ("database_id", "data"), note="appends CSV rows"),
)

FOOTER = (
    "page_id is any page you can open, wiki or project. "
    f"member_access is one of: {', '.join(MEMBER_ACCESS)}; comment reads like view. "
    "A share only adds rights. Project page shares need a project member. "
    "Create, nest at creation and file wiki pages with the `page` and `collection` tools. "
    f"scope: {', '.join(SCOPES)}. export_scope: {', '.join(EXPORT_SCOPES)}; "
    f"export_format: {', '.join(EXPORT_FORMATS)}. "
    "database data (JSON object): create {name, columns: [{name, type, options}], rows} or {name, csv}; "
    "update {name, view: {layout: table|board, sorts, filters, group_by}}; column {name, type, options}; "
    "row {values: {column name or id: value}}; import {csv}. Types: " + ", ".join(DB_TYPES) + ". "
    "Mermaid diagram in a page: put its source in description_html (tool `page`, create or update) as "
    '<pre><code class="language-mermaid">flowchart LR\n  A --> B</code></pre>; the editor shows it as a diagram.'
)

LEGACY: dict[str, str] = {}


def _wiki(suffix: str) -> str:
    return f"/api/plus/wiki/workspaces/{workspace_slug()}/{suffix}"


def _editor(suffix: str) -> str:
    return f"/api/plus/editor/workspaces/{workspace_slug()}/{suffix}"


def _pagesearch(suffix: str) -> str:
    return f"/api/plus/pagesearch/workspaces/{workspace_slug()}/{suffix}"


def _lot8(action: str, a: dict[str, Any]) -> Any:
    """Lot 8 : recherche, statistiques, export de pages. Le serveur valide export_scope et export_format."""
    if error := one_of("scope", a["scope"], SCOPES):
        return error
    if action == "search":
        if error := needs(action, query=a["query"]):
            return error
        params = {"q": a["query"], "scope": a["scope"] or "all", "include_archived": a["archived"]}
        if a["project_id"]:
            params["project_id"] = a["project_id"]
        return plus_request("GET", _pagesearch("search/"), params=params)
    if action == "space_stats":
        params = {"days": a["days"] or 30, "orphan_days": a["orphan_days"] or 90, "scope": a["scope"] or "all"}
        if a["project_id"]:
            params["project_id"] = a["project_id"]
        return plus_request("GET", _pagesearch("stats/"), params=params)
    if action == "page_stats":
        if error := needs(action, page_id=a["page_id"]):
            return error
        return plus_request("GET", _pagesearch(f"pages/{a['page_id']}/stats/"), params={"days": a["days"] or 30})
    # export_pages
    if error := needs(action, export_scope=a["export_scope"], export_format=a["export_format"]):
        return error
    params: dict[str, Any] = {"scope": a["export_scope"], "include_archived": a["archived"]}
    for key in ("page_id", "collection_id", "project_id"):
        if a[key]:
            params[key] = a[key]
    if a["export_scope"] == "page":
        params["include_children"] = not a["skip_children"]
    return plus_request(
        "POST",
        f"/api/plus/exports/workspaces/{workspace_slug()}/jobs/",
        json={"kind": "pages", "format": a["export_format"], "params": params},
    )


def _database(action: str, database_id: str, page_id: str, item_id: str, raw: str) -> Any:
    """Lot 12 : bases de données dans les pages. Le serveur valide les types et les valeurs."""
    on_page = action in ("database_list", "database_create")
    if error := (needs(action, page_id=page_id) if on_page else needs(action, database_id=database_id)):
        return error
    if action in ("database_update", "database_column", "database_row", "database_import"):
        if error := needs(action, data=raw):
            return error
    if action in ("database_column_delete", "database_row_delete"):
        if error := needs(action, item_id=item_id):
            return error
    try:
        data = json.loads(raw) if raw else {}
    except ValueError:
        data = None
    if not isinstance(data, dict):
        return "Error: data must be a JSON object."
    if on_page:
        path = f"/api/plus/pagedb/workspaces/{workspace_slug()}/pages/{page_id}/databases/"
        return plus_request("GET", path) if action == "database_list" else plus_request("POST", path, json=data)
    base = f"/api/plus/pagedb/workspaces/{workspace_slug()}/databases/{database_id}/"
    if action == "database_export":
        return plus_request("GET", f"{base}export/", params={"format": "json"})
    kind = "columns" if "column" in action else "rows"
    routes: dict[str, tuple[str, str]] = {
        "database_get": ("GET", base),
        "database_update": ("PATCH", base),
        "database_delete": ("DELETE", base),
        "database_column": ("PATCH", f"{base}columns/{item_id}/") if item_id else ("POST", f"{base}columns/"),
        "database_row": ("PATCH", f"{base}rows/{item_id}/") if item_id else ("POST", f"{base}rows/"),
        "database_column_delete": ("DELETE", f"{base}{kind}/{item_id}/"),
        "database_row_delete": ("DELETE", f"{base}{kind}/{item_id}/"),
        "database_import": ("POST", f"{base}import/"),
    }
    method, path = routes[action]
    return plus_request(method, path, json=data if method in ("POST", "PATCH") else None)


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name=NAME,
        description=build_description("plane-plus wiki tree, page moves and page shares.", ACTIONS, FOOTER),
        annotations=build_annotations(TITLE, ACTIONS),
    )
    def plus_wiki(
        action: Literal[
            "tree",
            "project_tree",
            "shared_with_me",
            "children",
            "breadcrumb",
            "move",
            "list_shares",
            "share",
            "unshare",
            "version_list",
            "version_get",
            "version_compare",
            "version_restore",
            "diagram_list",
            "diagram_get",
            "search",
            "page_stats",
            "space_stats",
            "export_pages",
            "database_list",
            "database_get",
            "database_create",
            "database_update",
            "database_delete",
            "database_column",
            "database_column_delete",
            "database_row",
            "database_row_delete",
            "database_export",
            "database_import",
        ],
        page_id: str = "",
        parent_id: str = "",
        project_id: str = "",
        user_id: str = "",
        share_id: str = "",
        member_access: str = "",
        archived: bool = False,
        version_id: str = "",
        against_version_id: str = "",
        diagram_id: str = "",
        query: str = "",
        scope: str = "",
        days: int = 0,
        orphan_days: int = 0,
        collection_id: str = "",
        export_scope: str = "",
        export_format: str = "",
        skip_children: bool = False,
        database_id: str = "",
        item_id: str = "",
        data: str = "",
    ) -> Any:
        if error := one_of("member_access", member_access, MEMBER_ACCESS):
            return error
        try:
            if action.startswith("database_"):
                return _database(action, database_id, page_id, item_id, data)
            if action in ("search", "page_stats", "space_stats", "export_pages"):
                args = {
                    "query": query,
                    "scope": scope,
                    "project_id": project_id,
                    "archived": archived,
                    "days": days,
                    "orphan_days": orphan_days,
                    "page_id": page_id,
                    "collection_id": collection_id,
                    "export_scope": export_scope,
                    "export_format": export_format,
                    "skip_children": skip_children,
                }
                return _lot8(action, args)
            if action == "tree":
                return plus_request("GET", _wiki("tree/"), params={"archived": "true" if archived else "false"})
            if action == "shared_with_me":
                return plus_request("GET", _wiki("shared-pages/"))
            if action == "project_tree":
                if error := needs(action, project_id=project_id):
                    return error
                return plus_request("GET", _wiki(f"projects/{project_id}/page-tree/"))
            if action == "diagram_get":
                if error := needs(action, diagram_id=diagram_id):
                    return error
                return plus_request("GET", _editor(f"diagrams/{diagram_id}/"))
            if error := needs(action, page_id=page_id):
                return error
            if action == "version_list":
                return plus_request("GET", _editor(f"pages/{page_id}/versions/"))
            if action == "diagram_list":
                return plus_request("GET", _editor(f"pages/{page_id}/diagrams/"))
            if action.startswith("version_"):
                if error := needs(action, version_id=version_id):
                    return error
                version = _editor(f"pages/{page_id}/versions/{version_id}/")
                if action == "version_get":
                    return plus_request("GET", version)
                if action == "version_compare":
                    params = {"against": against_version_id} if against_version_id else None
                    return plus_request("GET", version + "compare/", params=params)
                return plus_request("POST", version + "restore/")
            page = _wiki(f"pages/{page_id}/")
            if action == "children":
                return plus_request("GET", page + "children/")
            if action == "breadcrumb":
                return plus_request("GET", page + "breadcrumb/")
            if action == "move":
                return plus_request("POST", page + "move/", json={"parent_id": parent_id or None})
            if action == "list_shares":
                return plus_request("GET", page + "shares/")
            if action == "share":
                if error := needs(action, user_id=user_id, member_access=member_access):
                    return error
                return plus_request("POST", page + "shares/", json={"member": user_id, "access": member_access})
            if action == "unshare":
                if error := needs(action, share_id=share_id):
                    return error
                return plus_request("DELETE", page + f"shares/{share_id}/")
        except PlusError as exc:
            return f"Error: {exc}"
        return f"Error: unknown action '{action}'."
