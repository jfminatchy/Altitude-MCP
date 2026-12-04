"""plane-plus : outil regroupé des projets (lots 4 et 9).

- Lot 9 : `intake_*` (formulaires publics et adresse e-mail qui alimentent la boîte Intake, origine d'une
  demande) et `customer_*` (champs du fork sur une fiche client, clients d'une tâche). Les fiches clients,
  leurs propriétés, leurs demandes et leurs tâches passent par les outils officiels `customer`,
  `customer_property` et `customer_request` (le fork sert les chemins du SDK) ; les demandes Intake
  elles-mêmes par l'outil officiel `intake`.
"""

from __future__ import annotations

import json
from typing import Any, Literal

from fastmcp import FastMCP

from plane_mcp.plus.http import PlusError, plus_request, workspace_slug
from plane_mcp.toolkit import Action, build_annotations, build_description, needs

NAME = "plus_project"
TITLE = "Projects: intake forms, intake email, customers (plane-plus)"

FORM_FIELDS = ("name", "description", "fields", "ask_priority", "default_priority", "success_message")

ACTIONS = (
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
)

FOOTER = (
    "fields is a JSON array of {label, type: text|textarea|email|number|date|select, required, options}. "
    "default_priority: none, low, medium, high, urgent. email_domains: comma-separated domains. "
    "Customers themselves: tools customer, customer_property, customer_request; intake items: tool intake."
)

LEGACY: dict[str, str] = {}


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


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        name=NAME,
        description=build_description("plane-plus project actions.", ACTIONS, FOOTER),
        annotations=build_annotations(TITLE, ACTIONS),
    )
    def plus_project(
        action: Literal[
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
        ],
        project_id: str = "",
        form_id: str = "",
        workitem_id: str = "",
        customer_id: str = "",
        name: str = "",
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
    ) -> Any:
        try:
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
        except PlusError as exc:
            return f"Error: {exc}"
        return f"Error: unknown action '{action}'."
