"""plane-plus lot 6 : ce que les outils officiels `page` et `collection` ne couvrent pas.

Les pages d'espace (wiki), leurs sous-pages à la création et les collections passent par les
outils officiels : le fork sert les routes du SDK (api/v1/workspaces/<slug>/pages/ et
collections/). Cet outil ajoute le déplacement d'une page sous une autre, l'arborescence,
le fil d'Ariane et le partage d'une page avec des personnes précises.
"""

from __future__ import annotations

from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, needs, one_of

NAME = "plus_wiki"
TITLE = "Wiki tree and page shares (plane-plus)"

MEMBER_ACCESS = ("view", "comment", "edit")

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
)

FOOTER = (
    "page_id is any page you can open, wiki or project. "
    f"member_access is one of: {', '.join(MEMBER_ACCESS)}; comment reads like view. "
    "A share only adds rights. Project page shares need a project member. "
    "Create, nest at creation and file wiki pages with the `page` and `collection` tools."
)

LEGACY: dict[str, str] = {}


def _wiki(suffix: str) -> str:
    return f"/api/plus/wiki/workspaces/{workspace_slug()}/{suffix}"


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
        ],
        page_id: str = "",
        parent_id: str = "",
        project_id: str = "",
        user_id: str = "",
        share_id: str = "",
        member_access: str = "",
        archived: bool = False,
    ) -> Any:
        if error := one_of("member_access", member_access, MEMBER_ACCESS):
            return error
        try:
            if action == "tree":
                return plus_request("GET", _wiki("tree/"), params={"archived": "true" if archived else "false"})
            if action == "shared_with_me":
                return plus_request("GET", _wiki("shared-pages/"))
            if action == "project_tree":
                if error := needs(action, project_id=project_id):
                    return error
                return plus_request("GET", _wiki(f"projects/{project_id}/page-tree/"))
            if error := needs(action, page_id=page_id):
                return error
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
