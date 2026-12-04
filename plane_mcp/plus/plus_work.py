"""Outil plus_work (tâches) — lot 2 plane-plus : créer depuis un modèle, enregistrer comme modèle,
tâches récurrentes. Les lots 3 et 5 y ajoutent leurs actions (temps passé, actions en masse).

La gestion des modèles eux-mêmes (lister, créer, modifier, supprimer) passe par l'outil
officiel `template` : le fork sert les chemins du SDK plane-sdk qu'il appelle.
"""

from __future__ import annotations

import json
from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, needs

NAME = "plus_work"
TITLE = "Work items: templates, recurrence (plane-plus)"

ACTIONS = (
    Action(
        "template_list",
        (),
        ("project_id", "kind"),
        note="templates usable in a project (its own and the workspace's), or the workspace's without project_id",
        read=True,
    ),
    Action(
        "template_use",
        ("template_id", "project_id"),
        ("name",),
        note="creates a work item or a page in project_id from a workitem or page template; name overrides its title",
    ),
    Action(
        "project_from_template",
        ("template_id", "name", "identifier"),
        ("description", "network"),
        note="creates a project from a project template (states, labels, features, modules, starter work items)",
    ),
    Action("template_save_workitem", ("project_id", "workitem_id"), ("name",), note="saves a work item as a template"),
    Action("template_save_page", ("project_id", "page_id"), ("name",), note="saves a page as a page template"),
    Action(
        "template_save_project",
        ("project_id",),
        ("name", "include_workitems"),
        note="saves a project's states, labels, features and modules as a workspace project template",
    ),
    Action("recurring_list", ("project_id",), read=True),
    Action(
        "recurring_create",
        ("project_id", "frequency", "start_date"),
        (
            "template_id",
            "template_data",
            "interval",
            "weekdays",
            "month_day",
            "end_date",
            "occurrence_limit",
            "due_in_days",
        ),
        note="recurring work item: template_id or template_data (at least a name) plus a schedule",
    ),
    Action(
        "recurring_update",
        ("project_id", "recurrence_id"),
        (
            "is_active",
            "template_data",
            "interval",
            "weekdays",
            "month_day",
            "start_date",
            "end_date",
            "occurrence_limit",
            "due_in_days",
        ),
        note="only the fields you pass are changed; is_active=false pauses it",
    ),
    Action("recurring_delete", ("project_id", "recurrence_id"), destructive=True),
)

FOOTER = (
    "kind is one of: workitem, page, project. Manage templates themselves (create, update, delete) with the "
    "`template` tool. frequency is daily, weekly (weekdays: 0=Monday … 6=Sunday) or monthly (month_day 1-31, "
    "clamped to the month's last day); interval repeats every N days/weeks/months. Dates are YYYY-MM-DD in the "
    "project's timezone. The work item of an occurrence is created once, on its date; '{date}' in its name "
    "becomes the date. template_data is a JSON object: name, description_html, priority, state, labels, "
    "assignees (ids or names/emails)."
)

LEGACY: dict[str, str] = {}

KINDS = ("workitem", "page", "project")
# Vocabulaire du MCP (workitem) -> type côté serveur plane-plus.
SERVER_KIND = {"workitem": "work_item", "page": "page", "project": "project"}


def _ws() -> str:
    return f"/api/plus/templates/workspaces/{workspace_slug()}"


def _project(project_id: str) -> str:
    return f"{_ws()}/projects/{project_id}"


def _data(raw: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw)
    except ValueError as exc:
        raise PlusError(f"template_data must be a JSON object ({exc})") from exc
    if not isinstance(parsed, dict):
        raise PlusError("template_data must be a JSON object")
    return parsed


def _schedule(**fields: Any) -> dict[str, Any]:
    return {key: value for key, value in fields.items() if value is not None and value != ""}


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name=NAME,
        description=build_description("plane-plus work item actions: templates and recurrence.", ACTIONS, FOOTER),
        annotations=build_annotations(TITLE, ACTIONS),
    )
    def plus_work(
        action: Literal[
            "template_list",
            "template_use",
            "project_from_template",
            "template_save_workitem",
            "template_save_page",
            "template_save_project",
            "recurring_list",
            "recurring_create",
            "recurring_update",
            "recurring_delete",
        ],
        project_id: str = "",
        template_id: str = "",
        kind: str = "",
        name: str = "",
        identifier: str = "",
        description: str = "",
        network: int | None = None,
        workitem_id: str = "",
        page_id: str = "",
        include_workitems: bool = False,
        recurrence_id: str = "",
        template_data: str = "",
        frequency: Literal["daily", "weekly", "monthly"] | None = None,
        interval: int | None = None,
        weekdays: list[int] | None = None,
        month_day: int | None = None,
        start_date: str = "",
        end_date: str = "",
        occurrence_limit: int | None = None,
        due_in_days: int | None = None,
        is_active: bool | None = None,
    ) -> Any:
        try:
            if kind and kind not in KINDS:
                return f"Error: kind must be one of: {', '.join(KINDS)}."
            if action == "template_list":
                params = {"type": SERVER_KIND[kind]} if kind else {}
                if project_id:
                    return plus_request(
                        "GET", f"{_project(project_id)}/templates/", params={**params, "include_workspace": 1}
                    )
                return plus_request("GET", f"{_ws()}/templates/", params=params)
            if action == "project_from_template":
                if error := needs(action, template_id=template_id, name=name, identifier=identifier):
                    return error
                body = _schedule(name=name, identifier=identifier, description=description, network=network)
                return plus_request("POST", f"{_ws()}/templates/{template_id}/use/", json=body)

            if error := needs(action, project_id=project_id):
                return error
            project = _project(project_id)
            if action == "template_use":
                if error := needs(action, template_id=template_id):
                    return error
                body = {"project_id": project_id, **({"name": name} if name else {})}
                return plus_request("POST", f"{_ws()}/templates/{template_id}/use/", json=body)
            if action == "template_save_workitem":
                if error := needs(action, workitem_id=workitem_id):
                    return error
                return plus_request(
                    "POST", f"{project}/work-items/{workitem_id}/save-as-template/", json=_schedule(name=name)
                )
            if action == "template_save_page":
                if error := needs(action, page_id=page_id):
                    return error
                return plus_request("POST", f"{project}/pages/{page_id}/save-as-template/", json=_schedule(name=name))
            if action == "template_save_project":
                body = {**_schedule(name=name), "include_work_items": include_workitems}
                return plus_request("POST", f"{project}/save-as-template/", json=body)
            if action == "recurring_list":
                return plus_request("GET", f"{project}/recurrences/")

            body = _schedule(
                template_id=template_id,
                frequency=frequency,
                interval=interval,
                weekdays=weekdays,
                month_day=month_day,
                start_date=start_date,
                end_date=end_date,
                occurrence_limit=occurrence_limit,
                due_in_days=due_in_days,
                is_active=is_active,
            )
            if template_data:
                body["template_data"] = _data(template_data)
            if action == "recurring_create":
                if error := needs(action, frequency=frequency, start_date=start_date):
                    return error
                return plus_request("POST", f"{project}/recurrences/", json=body)
            if error := needs(action, recurrence_id=recurrence_id):
                return error
            if action == "recurring_update":
                return plus_request("PATCH", f"{project}/recurrences/{recurrence_id}/", json=body)
            if action == "recurring_delete":
                plus_request("DELETE", f"{project}/recurrences/{recurrence_id}/")
                return None
        except PlusError as exc:
            return f"Error: {exc}"
        return f"Error: unknown action '{action}'."
