"""plane-plus : outil regroupé des tâches (lots 2, 3, 5).

Lot 3 (temps passé) : actions `timesheet_*` et `export_*`.
La saisie simple du temps passe par l'outil officiel `work_log`, et le total par tâche d'un projet
par `project` (action worklog_summary) : le fork sert les routes du SDK. Les actions ci-dessous
ajoutent la saisie datée ou pour un membre, les semaines, leur validation, et la file d'export
(générique : les types viennent du serveur, `export_kinds`).
"""

from __future__ import annotations

import json
from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, needs

NAME = "plus_work"
TITLE = "Work items: time and exports (plane-plus)"

ACTIONS = (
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
)

FOOTER = (
    "duration in minutes; week/date YYYY-MM-DD (any day; default this week). Submitted or approved weeks "
    "are locked. approvals status: submitted (default), approved, rejected, all. Export kinds and formats come "
    "from export_kinds (time: worklogs, csv or xlsx); project_ids/user_ids comma-separated; params is JSON."
)

LEGACY: dict[str, str] = {}


def _drop_empty(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value not in (None, "", 0)}


def _ids(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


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


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name=NAME,
        description=build_description("plane-plus work item time tracking, timesheets and exports.", ACTIONS, FOOTER),
        annotations=build_annotations(TITLE, ACTIONS),
    )
    def plus_work(
        action: Literal[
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
    ) -> Any:
        args = dict(locals())
        try:
            topic, _, rest = action.partition("_")
            if topic == "timesheet":
                return _timesheet(rest, args)
            if topic == "export":
                return _export(rest, args)
        except PlusError as exc:
            return f"Error: {exc}"
        return f"Error: unknown action '{action}'."
