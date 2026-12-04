"""plane-plus : projets (lot 4 pilotage : états de projet, vues d'ensemble, mises à jour).

Les jalons passent par l'outil officiel « milestone » et l'activation des mises à jour par
« project » (update_features, project_updates) : le fork sert les chemins du SDK.

plane-plus : outil regroupé des projets (lots 4, 9 et 10).

- Lot 9 : `intake_*` (formulaires publics et adresse e-mail qui alimentent la boîte Intake, origine d'une
  demande) et `customer_*` (champs du fork sur une fiche client, clients d'une tâche). Les fiches clients,
  leurs propriétés, leurs demandes et leurs tâches passent par les outils officiels `customer`,
  `customer_property` et `customer_request` (le fork sert les chemins du SDK) ; les demandes Intake
  elles-mêmes par l'outil officiel `intake`.
- Lot 10 : `team_*` (équipes : aucun outil officiel), `initiative_overview` / `initiative_update_post`
  (avancement agrégé, mises à jour), `dashboard_share` (partage, filtre par équipe), `release_*`
  (changements, brouillon des notes, projets, commentaires, liens). Le reste passe par les outils
  officiels `initiative`, `dashboard`, `release`, `release_label`, `release_tag` et `workspace`
  (get_features), que le fork sert aux chemins du SDK.
- Lot 11 : `audit_*` (journal d'audit de l'espace, route du SDK audit-logs), `automation_*` (règles
  « quand / si / alors » d'un projet et leur historique ; le graphe complet est aux chemins du SDK
  api/v2/.../automations) et `github_*` (dépôts reliés, liens d'une tâche).
"""

from __future__ import annotations

import json
from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, needs

NAME = "plus_project"
TITLE = "Projects, intake, customers, teams, portfolio, audit, automations, GitHub (plane-plus)"


FORM_FIELDS = ("name", "description", "fields", "ask_priority", "default_priority", "success_message")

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
    # Lot 9 : demandes entrantes
    Action("intake_form_list", ("project_id",), note="public intake forms, with their public_path", read=True),
    Action("intake_form_create", ("project_id", "name"), FORM_FIELDS[1:], note="project admin"),
    Action(
        "intake_form_update",
        ("project_id", "form_id"),
        FORM_FIELDS + ("is_active", "regenerate_token"),
        note="is_active=false disables the public link; regenerate_token gives a new link",
    ),
    Action("intake_form_delete", ("project_id", "form_id"), destructive=True),
    Action("intake_email_get", ("project_id",), note="project address, settings, last messages", read=True),
    Action("intake_email_update", ("project_id",), ("is_enabled", "custom_address", "default_priority")),
    Action("intake_email_poll", ("project_id",), note="reads the mailbox now (otherwise every 2 minutes)"),
    Action(
        "intake_requester",
        ("project_id", "workitem_id"),
        note="origin of an intake work item: form or email, requester, extra fields, customers",
        read=True,
    ),
    # Lot 9 : clients
    Action(
        "customer_contact",
        ("customer_id",),
        ("contact_name", "phone", "email_domains"),
        note="fork fields of a customer; requests from email_domains are linked to it",
    ),
    Action("customer_for_workitem", ("workitem_id",), note="customers linked to a work item", read=True),
    # Lot 10 : portefeuille
    Action("team_list", read=True),
    Action("team_get", ("teamspace_id",), note="projects, active cycles, member load, open items", read=True),
    Action("team_create", ("name",), ("lead_id", "member_ids", "project_ids", "description"), note="workspace admin"),
    Action("team_update", ("teamspace_id",), ("name", "lead_id", "member_ids", "project_ids", "description")),
    Action("team_delete", ("teamspace_id",), destructive=True),
    Action("initiative_overview", ("initiative_id",), note="progress, projects, items, health", read=True),
    Action("initiative_update_post", ("initiative_id", "status", "text")),
    Action("dashboard_share", ("dashboard_id",), ("member_ids", "teamspace_id"), note="owner; team scopes it"),
    Action("release_changes", ("release_id",), note="progress and work items", read=True),
    Action("release_notes_draft", ("release_id",), note="HTML from done items, not saved", read=True),
    Action("release_set_projects", ("release_id", "project_ids")),
    Action("release_comment", ("release_id", "text")),
    Action("release_link", ("release_id", "url"), ("name",)),
    # Lot 11 : journal d'audit, automatisations, GitHub
    Action("audit_list", optional=("query", "after"), read=True),
    Action("audit_settings", optional=("retention_days",), note="days"),
    Action("automation_catalog", read=True),
    Action("automation_list", ("project_id",), read=True),
    Action("automation_save", ("project_id", "name", "rule"), ("automation_id", "is_enabled")),
    Action("automation_toggle", ("project_id", "automation_id", "is_enabled")),
    Action("automation_delete", ("project_id", "automation_id"), destructive=True),
    Action("automation_runs", ("project_id",), ("automation_id",), read=True),
    Action("github_repos", ("project_id",), read=True),
    Action("github_link", ("project_id", "name"), ("state_id",), note="name=owner/repo"),
    Action("github_update", ("project_id", "repository_id"), ("state_id", "is_active", "regenerate_token")),
    Action("github_unlink", ("project_id", "repository_id"), destructive=True),
    Action("github_deliveries", ("project_id", "repository_id"), read=True),
    Action("github_workitem", ("project_id", "workitem_id"), read=True),
)

FOOTER = (
    "group: planned|started|paused|completed|cancelled. status: on_track|at_risk|off_track. "
    "Dates YYYY-MM-DD ('' clears). Milestones: official milestone tool."
    " "
    "fields is a JSON array of {label, type: text|textarea|email|number|date|select, required, options}. "
    "default_priority: none, low, medium, high, urgent. email_domains: comma-separated domains. "
    "Customers themselves: tools customer, customer_property, customer_request; intake items: tool intake. "
    "*_ids: comma-separated UUIDs. Initiatives, dashboards, releases: official tools. "
    "after: next_cursor. query: JSON audit filters (category, event_name, actor_id, target_id, created_after, search). "
    "rule: JSON {trigger, conditions, actions} (automation_catalog). "
    "github state_id: state on PR merge ('none' clears)."
)

LEGACY: dict[str, str] = {}


def _root() -> str:
    return f"/api/plus/pilotage/workspaces/{workspace_slug()}"


def _given(**values: Any) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


def _project(project_id: str) -> str:
    return f"/api/plus/intake/workspaces/{workspace_slug()}/projects/{project_id}"


def _fields(raw: str) -> Any:
    try:
        value = json.loads(raw)
    except ValueError:
        raise PlusError('fields must be a JSON array, e.g. [{"label": "Order number", "type": "text"}].') from None
    if not isinstance(value, list):
        raise PlusError("fields must be a JSON array.")
    return value


def _dispatch_a(action: str, a: dict[str, Any]) -> Any:
    project_id = a["project_id"]  # noqa: F841
    module_id = a["module_id"]  # noqa: F841
    cycle_id = a["cycle_id"]  # noqa: F841
    state_id = a["state_id"]  # noqa: F841
    update_id = a["update_id"]  # noqa: F841
    comment_id = a["comment_id"]  # noqa: F841
    name = a["name"]  # noqa: F841
    group = a["group"]  # noqa: F841
    color = a["color"]  # noqa: F841
    default = a["default"]  # noqa: F841
    start_date = a["start_date"]  # noqa: F841
    target_date = a["target_date"]  # noqa: F841
    status = a["status"]  # noqa: F841
    text = a["text"]  # noqa: F841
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
    return f"Error: unknown action '{action}'."


def _ids(raw: str | None) -> list[str] | None:
    return None if raw is None else [part.strip() for part in raw.split(",") if part.strip()]


def _dispatch_c(action: str, a: dict[str, Any]) -> Any:
    """Lot 10 : routes api/plus/portfolio/."""
    root = f"/api/plus/portfolio/workspaces/{workspace_slug()}"
    team, initiative, release = a["teamspace_id"], a["initiative_id"], a["release_id"]
    if action == "team_list":
        return plus_request("GET", f"{root}/teamspaces/")
    if action in ("team_create", "team_update"):
        body = _given(
            name=a["name"],
            lead_id=a["lead_id"],
            member_ids=_ids(a["member_ids"]),
            project_ids=_ids(a["project_ids"]),
            description_html=f"<p>{a['description']}</p>" if a["description"] else None,
        )
        if action == "team_create":
            if error := needs(action, name=a["name"]):
                return error
            return plus_request("POST", f"{root}/teamspaces/", json=body)
        if error := needs(action, teamspace_id=team):
            return error
        return plus_request("PATCH", f"{root}/teamspaces/{team}/", json=body)
    if action in ("team_get", "team_delete"):
        if error := needs(action, teamspace_id=team):
            return error
        if action == "team_delete":
            return plus_request("DELETE", f"{root}/teamspaces/{team}/")
        return plus_request("GET", f"{root}/teamspaces/{team}/overview/")
    if action.startswith("initiative_"):
        if error := needs(action, initiative_id=initiative):
            return error
        if action == "initiative_overview":
            return plus_request("GET", f"{root}/initiatives/{initiative}/overview/")
        if error := needs(action, status=a["status"], text=a["text"]):
            return error
        body = {"status": a["status"], "description": a["text"]}
        return plus_request("POST", f"{root}/initiatives/{initiative}/updates/", json=body)
    if action == "dashboard_share":
        if error := needs(action, dashboard_id=a["dashboard_id"]):
            return error
        body = _given(shared_member_ids=_ids(a["member_ids"]), teamspace_id=team or None)
        return plus_request("PATCH", f"{root}/dashboards/{a['dashboard_id']}/", json=body)
    if error := needs(action, release_id=release):
        return error
    base = f"{root}/releases/{release}"
    if action == "release_changes":
        return plus_request("GET", f"{base}/work-items/")
    if action == "release_notes_draft":
        return plus_request("POST", f"{base}/changelog/")
    if action == "release_set_projects":
        if error := needs(action, project_ids=a["project_ids"]):
            return error
        return plus_request("PATCH", f"{base}/", json={"project_ids": _ids(a["project_ids"])})
    if action == "release_comment":
        if error := needs(action, text=a["text"]):
            return error
        return plus_request("POST", f"{base}/comments/", json={"comment_html": f"<p>{a['text']}</p>"})
    if action == "release_link":
        if error := needs(action, url=a["url"]):
            return error
        return plus_request("POST", f"{base}/links/", json=_given(url=a["url"], title=a["name"]))
    return f"Error: unknown action '{action}'."


def _dispatch_b(action: str, a: dict[str, Any]) -> Any:
    project_id = a["project_id"]  # noqa: F841
    form_id = a["form_id"]  # noqa: F841
    workitem_id = a["workitem_id"]  # noqa: F841
    customer_id = a["customer_id"]  # noqa: F841
    name = a["name"]  # noqa: F841
    description = a["description"]  # noqa: F841
    fields = a["fields"]  # noqa: F841
    ask_priority = a["ask_priority"]  # noqa: F841
    default_priority = a["default_priority"]  # noqa: F841
    success_message = a["success_message"]  # noqa: F841
    is_active = a["is_active"]  # noqa: F841
    regenerate_token = a["regenerate_token"]  # noqa: F841
    is_enabled = a["is_enabled"]  # noqa: F841
    custom_address = a["custom_address"]  # noqa: F841
    contact_name = a["contact_name"]  # noqa: F841
    phone = a["phone"]  # noqa: F841
    email_domains = a["email_domains"]  # noqa: F841
    if action.startswith("customer_"):
        customers = f"/api/plus/customers/workspaces/{workspace_slug()}"
        if action == "customer_for_workitem":
            if error := needs(action, workitem_id=workitem_id):
                return error
            return plus_request("GET", f"{customers}/issues/{workitem_id}/customers/")
        if error := needs(action, customer_id=customer_id):
            return error
        changes = {
            key: value
            for key, value in {
                "contact_name": contact_name,
                "phone": phone,
                "email_domains": email_domains,
            }.items()
            if value is not None
        }
        return plus_request("PATCH", f"{customers}/customers/{customer_id}/", json=changes)

    if error := needs(action, project_id=project_id):
        return error
    base = _project(project_id)
    if action == "intake_form_list":
        return plus_request("GET", f"{base}/forms/")
    if action in ("intake_form_create", "intake_form_update"):
        data: dict[str, Any] = {
            key: value
            for key, value in {
                "name": name or None,
                "description": description,
                "ask_priority": ask_priority,
                "default_priority": default_priority or None,
                "success_message": success_message,
                "is_active": is_active,
            }.items()
            if value is not None
        }
        if fields:
            data["fields"] = _fields(fields)
        if action == "intake_form_create":
            if error := needs(action, name=name):
                return error
            return plus_request("POST", f"{base}/forms/", json=data)
        if error := needs(action, form_id=form_id):
            return error
        if regenerate_token:
            data["regenerate_token"] = True
        return plus_request("PATCH", f"{base}/forms/{form_id}/", json=data)
    if action == "intake_form_delete":
        if error := needs(action, form_id=form_id):
            return error
        plus_request("DELETE", f"{base}/forms/{form_id}/")
        return None
    if action == "intake_email_get":
        return plus_request("GET", f"{base}/email/")
    if action == "intake_email_update":
        changes = {
            key: value
            for key, value in {
                "is_enabled": is_enabled,
                "custom_address": custom_address,
                "default_priority": default_priority or None,
            }.items()
            if value is not None
        }
        return plus_request("PATCH", f"{base}/email/", json=changes)
    if action == "intake_email_poll":
        return plus_request("POST", f"{base}/email/poll/")
    if action == "intake_requester":
        if error := needs(action, workitem_id=workitem_id):
            return error
        return plus_request("GET", f"{base}/issues/{workitem_id}/requester/")
    return f"Error: unknown action '{action}'."


def _json_object(raw: str, message: str) -> dict[str, Any]:
    try:
        value = json.loads(raw)
    except ValueError:
        raise PlusError(message) from None
    if not isinstance(value, dict):
        raise PlusError(message)
    return value


def _dispatch_d(action: str, a: dict[str, Any]) -> Any:
    """Lot 11 : journal d'audit, automatisations, GitHub."""
    slug = workspace_slug()
    if action == "audit_list":
        params: dict[str, Any] = {"paginate": "cursor", "per_page": 50}
        if a["query"]:
            params.update(_json_object(a["query"], 'query must be a JSON object, e.g. {"category": "member"}.'))
        if a["after"]:
            params["cursor"] = a["after"]
        return plus_request("GET", f"/api/v2/workspaces/{slug}/audit-logs/", params=params)
    if action == "audit_settings":
        url = f"/api/plus/events/workspaces/{slug}/audit/settings/"
        if a["retention_days"] is None:
            return plus_request("GET", url)
        return plus_request("PATCH", url, json={"retention_days": a["retention_days"]})
    if action == "automation_catalog":
        return plus_request("GET", f"/api/plus/automations/workspaces/{slug}/catalog/")
    project_id = a["project_id"]
    if error := needs(action, project_id=project_id):
        return error
    if action.startswith("automation_"):
        return _automation(action, a, f"/api/plus/automations/workspaces/{slug}/projects/{project_id}")
    return _github(action, a, f"/api/plus/github/workspaces/{slug}/projects/{project_id}")


def _automation(action: str, a: dict[str, Any], base: str) -> Any:
    automation_id = a["automation_id"]
    if action == "automation_list":
        return plus_request("GET", f"{base}/rules/")
    if action == "automation_runs":
        return plus_request("GET", f"{base}/runs/", params=_given(automation_id=automation_id or None))
    if action == "automation_save":
        if error := needs(action, name=a["name"], rule=a["rule"]):
            return error
        body: dict[str, Any] = {"name": a["name"], "rule": a["rule"]}  # rule : JSON lu par le serveur
        if a["is_enabled"] is not None:
            body["is_enabled"] = a["is_enabled"]
        if automation_id:
            return plus_request("PUT", f"{base}/rules/{automation_id}/", json=body)
        return plus_request("POST", f"{base}/rules/", json=body)
    if error := needs(action, automation_id=automation_id):
        return error
    if action == "automation_toggle":
        if error := needs(action, is_enabled=a["is_enabled"]):
            return error
        return plus_request("POST", f"{base}/rules/{automation_id}/status/", json={"is_enabled": a["is_enabled"]})
    plus_request("DELETE", f"{base}/rules/{automation_id}/")
    return None


def _github(action: str, a: dict[str, Any], base: str) -> Any:
    if action == "github_repos":
        return plus_request("GET", f"{base}/repositories/")
    if action == "github_link":
        if error := needs(action, name=a["name"]):
            return error
        body = {"repository": a["name"], "merged_state_id": a["state_id"] or None}
        return plus_request("POST", f"{base}/repositories/", json=body)
    if action == "github_workitem":
        if error := needs(action, workitem_id=a["workitem_id"]):
            return error
        return plus_request("GET", f"{base}/work-items/{a['workitem_id']}/github/")
    repository_id = a["repository_id"]
    if error := needs(action, repository_id=repository_id):
        return error
    repo = f"{base}/repositories/{repository_id}"
    if action == "github_deliveries":
        return plus_request("GET", f"{repo}/deliveries/")
    if action == "github_unlink":
        plus_request("DELETE", f"{repo}/")
        return None
    changes: dict[str, Any] = _given(is_active=a["is_active"])
    if a["state_id"]:
        changes["merged_state_id"] = None if a["state_id"] == "none" else a["state_id"]
    if a["regenerate_token"]:
        changes["regenerate_secret"] = True
    return plus_request("PATCH", f"{repo}/", json=changes)


ACTIONS_A = frozenset(
    [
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
    ]
)


PORTFOLIO = ("team", "initiative", "dashboard", "release")


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name=NAME,
        description=build_description(
            "plane-plus project actions: states, overviews, updates, intake, customers, teams, portfolio, "
            "audit log, automations, GitHub.",
            ACTIONS,
            FOOTER,
        ),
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
            "intake_form_list",
            "intake_form_create",
            "intake_form_update",
            "intake_form_delete",
            "intake_email_get",
            "intake_email_update",
            "intake_email_poll",
            "intake_requester",
            "customer_contact",
            "customer_for_workitem",
            "team_list",
            "team_get",
            "team_create",
            "team_update",
            "team_delete",
            "initiative_overview",
            "initiative_update_post",
            "dashboard_share",
            "release_changes",
            "release_notes_draft",
            "release_set_projects",
            "release_comment",
            "release_link",
            "audit_list",
            "audit_settings",
            "automation_catalog",
            "automation_list",
            "automation_save",
            "automation_toggle",
            "automation_delete",
            "automation_runs",
            "github_repos",
            "github_link",
            "github_update",
            "github_unlink",
            "github_deliveries",
            "github_workitem",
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
        form_id: str = "",
        workitem_id: str = "",
        customer_id: str = "",
        description: str | None = None,
        fields: str = "",
        ask_priority: bool | None = None,
        default_priority: str = "",
        success_message: str | None = None,
        is_active: bool | None = None,
        regenerate_token: bool = False,
        is_enabled: bool | None = None,
        custom_address: str | None = None,
        contact_name: str | None = None,
        phone: str | None = None,
        email_domains: str | None = None,
        teamspace_id: str = "",
        initiative_id: str = "",
        dashboard_id: str = "",
        release_id: str = "",
        lead_id: str | None = None,
        member_ids: str | None = None,
        project_ids: str | None = None,
        url: str = "",
        automation_id: str = "",
        repository_id: str = "",
        rule: str = "",
        query: str = "",
        after: str = "",
        retention_days: int | None = None,
    ) -> Any:
        a = dict(locals())
        try:
            if action.startswith(("audit_", "automation_", "github_")):
                return _dispatch_d(action, a)
            if action in ACTIONS_A:
                return _dispatch_a(action, a)
            return _dispatch_c(action, a) if action.split("_")[0] in PORTFOLIO else _dispatch_b(action, a)
        except PlusError as exc:
            return f"Error: {exc}"
