"""plane-plus : décisions de tri de l'intake, par la route que Plane sert vraiment.

Le SDK propose `intake.update_status()`, qui envoie un PATCH sur
`intake-issues/<id>/status` : cette route n'existe pas dans l'API de Plane 1.5.1
(HTTP 404). Le statut, le report et le doublon passent par le PATCH de
`intake-issues/<id>/`, comme la source.
"""

import pytest


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        ({"status": 1}, {"status": 1}),
        ({"status": -1}, {"status": -1}),
        ({"status": -2}, {"status": -2}),
        ({"status": 0, "snoozed_till": "2026-12-31T00:00:00Z"}, {"status": 0, "snoozed_till": "2026-12-31T00:00:00Z"}),
        ({"status": 2, "duplicate_to": "issue-9"}, {"status": 2, "duplicate_to": "issue-9"}),
        ({"source": "EMAIL", "source_email": "a@example.com"}, {"source": "EMAIL", "source_email": "a@example.com"}),
    ],
    ids=["accept", "decline", "pending", "snooze", "duplicate", "source"],
)
def test_update_uses_the_intake_issue_route(registered, spy, arguments, expected):
    registered["intake"].fn(action="update", project_id="project-1", workitem_id="issue-1", **arguments)

    call = spy.recorder.only()
    assert call.method == "intake.update"
    assert call.kwargs["project_id"] == "project-1"
    assert call.kwargs["work_item_id"] == "issue-1"
    assert call.kwargs["data"].model_dump(exclude_none=True, mode="json") == expected
