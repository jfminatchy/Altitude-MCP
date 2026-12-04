"""Lot 1 plane-plus : cycles en cours, démarrage / arrêt, automatisations, avancement quotidien."""

from __future__ import annotations

from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, needs

NAME = "plus_cycle"
TITLE = "Cycles (plane-plus)"

ACTIONS = (
    Action("list_active", note="cycles en cours de tous les projets de l'utilisateur", read=True),
    Action("start", ("project_id", "cycle_id"), note="démarre maintenant un cycle à venir"),
    Action(
        "stop",
        ("project_id", "cycle_id"),
        ("transfer_to_cycle_id",),
        note="termine maintenant un cycle en cours ; reporte les tâches non terminées vers transfer_to_cycle_id",
    ),
    Action("daily_progress", ("project_id", "cycle_id"), read=True),
    Action("get_settings", ("project_id",), read=True),
    Action(
        "update_settings",
        ("project_id",),
        ("auto_transfer", "auto_schedule", "cycle_duration_days", "gap_days", "upcoming_count", "name_template"),
    ),
)

FOOTER = (
    "daily_progress returns one entry per day with counts per state group "
    "(backlog, unstarted, started, completed, cancelled). update_settings needs project admin rights."
)

LEGACY: dict[str, str] = {}


def _project(project_id: str) -> str:
    return f"/api/plus/cycles/workspaces/{workspace_slug()}/projects/{project_id}"


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name=NAME,
        description=build_description("plane-plus cycle actions and automations.", ACTIONS, FOOTER),
        annotations=build_annotations(TITLE, ACTIONS),
    )
    def plus_cycle(
        action: Literal["list_active", "start", "stop", "daily_progress", "get_settings", "update_settings"],
        project_id: str = "",
        cycle_id: str = "",
        transfer_to_cycle_id: str = "",
        auto_transfer: bool | None = None,
        auto_schedule: bool | None = None,
        cycle_duration_days: int | None = None,
        gap_days: int | None = None,
        upcoming_count: int | None = None,
        name_template: str | None = None,
    ) -> Any:
        try:
            if action == "list_active":
                return plus_request("GET", f"/api/plus/cycles/workspaces/{workspace_slug()}/active-cycles/")
            if error := needs(action, project_id=project_id):
                return error
            if action == "get_settings":
                return plus_request("GET", f"{_project(project_id)}/settings/")
            if action == "update_settings":
                changes = {
                    key: value
                    for key, value in {
                        "auto_transfer": auto_transfer,
                        "auto_schedule": auto_schedule,
                        "cycle_duration_days": cycle_duration_days,
                        "gap_days": gap_days,
                        "upcoming_count": upcoming_count,
                        "name_template": name_template,
                    }.items()
                    if value is not None
                }
                return plus_request("PATCH", f"{_project(project_id)}/settings/", json=changes)
            if error := needs(action, cycle_id=cycle_id):
                return error
            cycle = f"{_project(project_id)}/cycles/{cycle_id}"
            if action == "start":
                return plus_request("POST", f"{cycle}/start/")
            if action == "stop":
                return plus_request(
                    "POST", f"{cycle}/stop/", json={"transfer_to_cycle_id": transfer_to_cycle_id or None}
                )
            if action == "daily_progress":
                return plus_request("GET", f"{cycle}/daily-progress/")
        except PlusError as exc:
            return f"Error: {exc}"
        return f"Error: unknown action '{action}'."
