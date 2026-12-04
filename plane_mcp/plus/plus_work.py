"""plane-plus : outil regroupé des tâches (lots 2, 3, 5).

- Lot 2 : `template_*`, `project_from_template`, `recurring_*` (créer depuis un modèle, enregistrer comme
  modèle, tâches récurrentes). La gestion des modèles eux-mêmes passe par l'outil officiel `template`.
- Lot 3 : `timesheet_*` et `export_*` (temps passé daté ou pour un membre, semaines et leur validation,
  file d'export générique). La saisie simple passe par l'outil officiel `work_log`.
- Lot 5 : `bulk_update`, `bulk_archive`, `bulk_delete` (modifications en masse, avec l'activité de chaque
  tâche) et `dependency_graph` (dépendances d'un projet et contraintes de dates non respectées). Créer ou
  supprimer une dépendance passe par l'outil officiel `workitem_relation` (le fork sert ses routes).
"""

from __future__ import annotations

import json
from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, coerce_list, needs

NAME = "plus_work"
TITLE = "Work items: templates, recurrence, time, exports, bulk (plane-plus)"

ACTIONS = (
    # Lot 2 : modèles et récurrence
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
    # Lot 3 : temps passé, validation, exports
    # Lot 3 : temps passé et validation des feuilles de temps
    Action("timesheet_issue_logs", ("project_id", "workitem_id"), note="time on a work item + total", read=True),
    Action(
        "timesheet_log",
        ("project_id", "workitem_id", "duration"),
        ("date", "description", "logged_by"),
        note="logged_by: admins log for a member",
    ),
    Action("timesheet_week", (), ("week", "user_id"), note="a person's week, rows per work item", read=True),
    Action("timesheet_project_week", ("project_id",), ("week",), note="rows per person (admins)", read=True),
    Action("timesheet_submit", (), ("week", "project_id"), note="locks the week"),
    Action("timesheet_withdraw", (), ("week", "project_id"), note="undo a pending submit"),
    Action("timesheet_approvals", (), ("status", "project_id", "user_id", "week"), read=True),
    Action("timesheet_submission", ("submission_id",), note="logs and history", read=True),
    Action("timesheet_approve", ("submission_id",)),
    Action("timesheet_reject", ("submission_id", "reason")),
    Action("timesheet_reopen", ("submission_id",), ("reason",), note="unlock an approved week"),
    # Lot 3 : file d'export
    Action("export_kinds", note="export kinds and formats", read=True),
    Action(
        "export_create",
        ("kind", "format"),
        ("project_ids", "user_ids", "date_from", "date_to", "include_without_time", "params"),
        note="queued; poll export_status then export_download",
    ),
    Action("export_list", (), ("kind",), read=True),
    Action("export_status", ("job_id",), read=True),
    Action("export_download", ("job_id",), note="15-minute link", read=True),
    # Lot 5 : opérations en masse et dépendances
    Action(
        "bulk_update",
        ("project_id", "workitem_ids"),
        ("changes", "add", "remove", "all_or_none"),
        note="same change on each work item, logged in its activity",
    ),
    Action("bulk_archive", ("project_id", "workitem_ids"), ("all_or_none",), note="completed or cancelled only"),
    Action(
        "bulk_delete",
        ("project_id", "workitem_ids"),
        ("all_or_none",),
        note="members delete only their own",
        destructive=True,
    ),
    Action(
        "dependency_graph",
        ("project_id",),
        ("conflicts_only",),
        note="dependencies with date conflicts",
        read=True,
    ),
)

FOOTER = (
    "kind is one of: workitem, page, project. Manage templates themselves (create, update, delete) with the "
    "`template` tool. frequency is daily, weekly (weekdays: 0=Monday … 6=Sunday) or monthly (month_day 1-31, "
    "clamped to the month's last day); interval repeats every N days/weeks/months. Dates are YYYY-MM-DD in the "
    "project's timezone. The work item of an occurrence is created once, on its date; '{date}' in its name "
    "becomes the date. template_data is a JSON object: name, description_html, priority, state, labels, "
    "assignees (ids or names/emails)."
    " "
    "duration in minutes; week/date YYYY-MM-DD (any day; default this week). Submitted or approved weeks "
    "are locked. approvals status: submitted (default), approved, rejected, all. Export kinds and formats come "
    "from export_kinds (time: worklogs, csv or xlsx); project_ids/user_ids comma-separated; params is JSON."
    " "
    "bulk_*: workitem_ids list (max 500). changes is a JSON object of fields to set (null clears): state_id, "
    "priority, start_date, target_date, cycle_id, parent_id, estimate_point, name, or a full assignee_ids/"
    "label_ids/module_ids list; add/remove are JSON objects of those three lists. Rows succeed or fail one by "
    "one unless all_or_none. Create or remove dependencies with the workitem_relation tool."
)

LEGACY: dict[str, str] = {}


def _drop_empty(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value not in (None, "", 0)}


def _ids(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _json_object(value: Any, name: str) -> dict[str, Any] | None:
    if value in (None, ""):
        return None
    if isinstance(value, dict):
        return value
    try:
        data = json.loads(value)
    except (TypeError, ValueError):
        data = None
    if not isinstance(data, dict):
        raise ValueError(f"Error: {name} must be a JSON object.")
    return data


def _bulk(action: str, a: dict[str, Any]) -> Any:
    """Lot 5 : routes api/plus/bulk/ (modifications en masse, graphe des dépendances)."""
    name = "dependency_graph" if action == "dependency_graph" else f"bulk_{action}"
    if error := needs(name, project_id=a["project_id"]):
        return error
    base = f"/api/plus/bulk/workspaces/{workspace_slug()}/projects/{a['project_id']}"
    if action == "dependency_graph":
        params = {"conflicts_only": "true"} if a["conflicts_only"] else None
        return plus_request("GET", f"{base}/dependencies/", params=params)
    # Liste, liste JSON ou identifiants séparés par des virgules (même dans un seul élément).
    ids = [part for item in coerce_list(a["workitem_ids"]) or [] for part in coerce_list(item) or []]
    if error := needs(name, workitem_ids=ids):
        return error
    body: dict[str, Any] = {"issue_ids": ids, "all_or_none": bool(a["all_or_none"])}
    if action == "update":
        try:
            for key, field in (("set", "changes"), ("add", "add"), ("remove", "remove")):
                value = _json_object(a[field], field)
                if value is not None:
                    body[key] = value
        except ValueError as exc:
            return str(exc)
    return plus_request("POST", f"{base}/issues/bulk-{action}/", json=body)


def _timesheet(action: str, a: dict[str, Any]) -> Any:
    """Lot 3 : routes api/plus/worklogs/."""
    ws = f"/api/plus/worklogs/workspaces/{workspace_slug()}"
    if action in ("issue_logs", "log"):
        if error := needs(f"timesheet_{action}", project_id=a["project_id"], workitem_id=a["workitem_id"]):
            return error
        path = f"{ws}/projects/{a['project_id']}/issues/{a['workitem_id']}/worklogs/"
        if action == "issue_logs":
            return plus_request("GET", path)
        if error := needs("timesheet_log", duration=a["duration"]):
            return error
        body = _drop_empty({k: a[k] for k in ("duration", "date", "description", "logged_by")})
        return plus_request("POST", path, json=body)
    if action == "week":
        return plus_request("GET", f"{ws}/timesheet/", params=_drop_empty({"week": a["week"], "user": a["user_id"]}))
    if action == "project_week":
        if error := needs("timesheet_project_week", project_id=a["project_id"]):
            return error
        params = _drop_empty({"week": a["week"]})
        return plus_request("GET", f"{ws}/projects/{a['project_id']}/timesheet/", params=params)
    if action in ("submit", "withdraw"):
        body = _drop_empty({"week": a["week"], "project_id": a["project_id"]})
        return plus_request("POST", f"{ws}/timesheet/{action}/", json=body)
    if action == "approvals":
        params = _drop_empty(
            {"status": a["status"], "project_id": a["project_id"], "user": a["user_id"], "week": a["week"]}
        )
        return plus_request("GET", f"{ws}/approvals/", params=params)
    if error := needs(f"timesheet_{action}", submission_id=a["submission_id"]):
        return error
    if action == "submission":
        return plus_request("GET", f"{ws}/submissions/{a['submission_id']}/")
    if action == "reject" and (error := needs("timesheet_reject", reason=a["reason"])):
        return error
    return plus_request("POST", f"{ws}/submissions/{a['submission_id']}/{action}/", json={"reason": a["reason"]})


def _export(action: str, a: dict[str, Any]) -> Any:
    """Lot 3 : file d'export api/plus/exports/ (générique)."""
    ws = f"/api/plus/exports/workspaces/{workspace_slug()}"
    if action == "kinds":
        return plus_request("GET", f"{ws}/kinds/")
    if action == "list":
        return plus_request("GET", f"{ws}/jobs/", params={"kind": a["kind"]} if a["kind"] else None)
    if action == "create":
        if error := needs("export_create", kind=a["kind"], format=a["format"]):
            return error
        try:
            extra = json.loads(a["params"]) if a["params"] else {}
        except ValueError:
            extra = None
        if not isinstance(extra, dict):
            return "Error: params must be a JSON object."
        filters = {
            "project_ids": _ids(a["project_ids"]),
            "user_ids": _ids(a["user_ids"]),
            "date_from": a["date_from"] or None,
            "date_to": a["date_to"] or None,
            "include_without_time": a["include_without_time"],
        }
        body = {"kind": a["kind"], "format": a["format"], "params": {**filters, **extra}}
        return plus_request("POST", f"{ws}/jobs/", json=body)
    if error := needs(f"export_{action}", job_id=a["job_id"]):
        return error
    if action == "status":
        return plus_request("GET", f"{ws}/jobs/{a['job_id']}/")
    return plus_request("GET", f"{ws}/jobs/{a['job_id']}/download/")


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


def _templates(action: str, a: dict[str, Any]) -> Any:
    """Lot 2 : routes api/plus/templates/."""
    project_id, template_id, kind, name = a["project_id"], a["template_id"], a["kind"], a["name"]
    identifier, description, network = a["identifier"], a["description"], a["network"]
    workitem_id, page_id, include_workitems = a["workitem_id"], a["page_id"], a["include_workitems"]
    recurrence_id, template_data, frequency = a["recurrence_id"], a["template_data"], a["frequency"]
    interval, weekdays, month_day = a["interval"], a["weekdays"], a["month_day"]
    start_date, end_date, occurrence_limit = a["start_date"], a["end_date"], a["occurrence_limit"]
    due_in_days, is_active = a["due_in_days"], a["is_active"]
    if kind and kind not in KINDS:
        return f"Error: kind must be one of: {', '.join(KINDS)}."
    if action == "template_list":
        params = {"type": SERVER_KIND[kind]} if kind else {}
        if project_id:
            return plus_request("GET", f"{_project(project_id)}/templates/", params={**params, "include_workspace": 1})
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
        return plus_request("POST", f"{project}/work-items/{workitem_id}/save-as-template/", json=_schedule(name=name))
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
    return f"Error: unknown action '{action}'."


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name=NAME,
        description=build_description(
            "plane-plus work item actions: templates, recurrence, time tracking, timesheets, exports, bulk "
            "changes, dependencies.",
            ACTIONS,
            FOOTER,
        ),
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
            "timesheet_issue_logs",
            "timesheet_log",
            "timesheet_week",
            "timesheet_project_week",
            "timesheet_submit",
            "timesheet_withdraw",
            "timesheet_approvals",
            "timesheet_submission",
            "timesheet_approve",
            "timesheet_reject",
            "timesheet_reopen",
            "export_kinds",
            "export_create",
            "export_list",
            "export_status",
            "export_download",
            "bulk_update",
            "bulk_archive",
            "bulk_delete",
            "dependency_graph",
        ],
        project_id: str = "",
        workitem_id: str = "",
        duration: int = 0,
        date: str = "",
        description: str = "",
        logged_by: str = "",
        week: str = "",
        user_id: str = "",
        status: str = "",
        submission_id: str = "",
        reason: str = "",
        kind: str = "",
        format: str = "",
        project_ids: str = "",
        user_ids: str = "",
        date_from: str = "",
        date_to: str = "",
        include_without_time: bool = False,
        params: str = "",
        job_id: str = "",
        template_id: str = "",
        name: str = "",
        identifier: str = "",
        network: int | None = None,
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
        workitem_ids: list[str] | None = None,
        changes: str = "",
        add: str = "",
        remove: str = "",
        all_or_none: bool = False,
        conflicts_only: bool = False,
    ) -> Any:
        args = dict(locals())
        try:
            topic, _, rest = action.partition("_")
            if topic == "timesheet":
                return _timesheet(rest, args)
            if topic == "export":
                return _export(rest, args)
            if topic == "bulk" or action == "dependency_graph":
                return _bulk(rest if topic == "bulk" else action, args)
            return _templates(action, args)
        except PlusError as exc:
            return f"Error: {exc}"
