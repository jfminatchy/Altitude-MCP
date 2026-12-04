"""plane-plus : projets (lot 4 pilotage : états de projet, vues d'ensemble, mises à jour).

Les jalons passent par l'outil officiel « milestone » et l'activation des mises à jour par
« project » (update_features, project_updates) : le fork sert les chemins du SDK.
"""

from __future__ import annotations

from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, needs

NAME = "plus_project"
TITLE = "Projects (plane-plus)"

ACTIONS = (
    Action("states", note="workspace project states", read=True),
    Action("state_create", ("name",), ("group", "color", "default"), note="workspace admin"),
    Action("state_update", ("state_id",), ("name", "group", "color", "default"), note="workspace admin"),
    Action("state_delete", ("state_id",), destructive=True),
    Action("projects", optional=("state_id", "group"), note="state and dates of each project", read=True),
    Action(
        "project_set",
        ("project_id",),
        ("state_id", "start_date", "target_date"),
        note="project admin",
    ),
    Action("overview", ("project_id",), ("module_id",), note="project, or module, summary", read=True),
    Action("updates", ("project_id",), ("cycle_id", "module_id"), note="newest first", read=True),
    Action("update_post", ("project_id", "status", "text"), ("cycle_id", "module_id")),
    Action("update_edit", ("project_id", "update_id"), ("status", "text"), note="author only"),
    Action("update_delete", ("project_id", "update_id"), destructive=True),
    Action("comments", ("project_id", "update_id"), read=True),
    Action("comment_add", ("project_id", "update_id", "text")),
    Action("comment_delete", ("project_id", "update_id", "comment_id"), destructive=True),
)

FOOTER = (
    "group: planned|started|paused|completed|cancelled. status: on_track|at_risk|off_track. "
    "Dates YYYY-MM-DD ('' clears). Milestones: official milestone tool."
)

LEGACY: dict[str, str] = {}


def _root() -> str:
    return f"/api/plus/pilotage/workspaces/{workspace_slug()}"


def _given(**values: Any) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name=NAME,
        description=build_description("plane-plus project steering.", ACTIONS, FOOTER),
        annotations=build_annotations(TITLE, ACTIONS),
    )
    def plus_project(
        action: Literal[
            "states",
            "state_create",
            "state_update",
            "state_delete",
            "projects",
            "project_set",
            "overview",
            "updates",
            "update_post",
            "update_edit",
            "update_delete",
            "comments",
            "comment_add",
            "comment_delete",
        ],
        project_id: str = "",
        module_id: str = "",
        cycle_id: str = "",
        state_id: str = "",
        update_id: str = "",
        comment_id: str = "",
        name: str | None = None,
        group: str | None = None,
        color: str | None = None,
        default: bool | None = None,
        start_date: str | None = None,
        target_date: str | None = None,
        status: str | None = None,
        text: str | None = None,
    ) -> Any:
        try:
            root = _root()
            if action == "states":
                return plus_request("GET", f"{root}/project-states/")
            body = _given(name=name, group=group, color=color, default=default)
            if action == "state_create":
                if error := needs(action, name=name):
                    return error
                return plus_request("POST", f"{root}/project-states/", json=body)
            if action == "state_update":
                if error := needs(action, state_id=state_id):
                    return error
                return plus_request("PATCH", f"{root}/project-states/{state_id}/", json=body)
            if action == "state_delete":
                if error := needs(action, state_id=state_id):
                    return error
                return plus_request("DELETE", f"{root}/project-states/{state_id}/")
            if action == "projects":
                params = _given(state_id=state_id or None, group=group)
                return plus_request("GET", f"{root}/projects-pilotage/", params=params)

            if error := needs(action, project_id=project_id):
                return error
            project = f"{root}/projects/{project_id}"
            if action == "project_set":
                body = _given(state_id=state_id or None, start_date=start_date, target_date=target_date)
                return plus_request("PATCH", f"{project}/pilotage/", json=body)
            if action == "overview":
                if module_id:
                    return plus_request("GET", f"{project}/modules/{module_id}/overview/")
                return plus_request("GET", f"{project}/overview/")
            if action == "updates":
                params = _given(cycle_id=cycle_id or None, module_id=module_id or None)
                return plus_request("GET", f"{project}/updates/", params=params)
            if action == "update_post":
                if error := needs(action, status=status, text=text):
                    return error
                body = _given(status=status, description=text, cycle_id=cycle_id or None, module_id=module_id or None)
                return plus_request("POST", f"{project}/updates/", json=body)

            if error := needs(action, update_id=update_id):
                return error
            update = f"{project}/updates/{update_id}"
            if action == "update_edit":
                return plus_request("PATCH", f"{update}/", json=_given(status=status, description=text))
            if action == "update_delete":
                return plus_request("DELETE", f"{update}/")
            if action == "comments":
                return plus_request("GET", f"{update}/comments/")
            if action == "comment_add":
                if error := needs(action, text=text):
                    return error
                return plus_request("POST", f"{update}/comments/", json={"description": text})
            if action == "comment_delete":
                if error := needs(action, comment_id=comment_id):
                    return error
                return plus_request("DELETE", f"{update}/comments/{comment_id}/")
        except PlusError as exc:
            return f"Error: {exc}"
        return f"Error: unknown action '{action}'."
