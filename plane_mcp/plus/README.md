# Outils MCP plane-plus

Outils des fonctionnalités ajoutées par le fork plane-plus (`~/apps/plane-plus`).
Ils appellent les routes `api/plus/...` avec la clé d'API (`PLANE_API_KEY` ou en-tête `x-api-key`).
Les fonctionnalités que le SDK `plane-sdk` couvre déjà passent par les outils officiels.

**Au plus 4 outils**, regroupés par domaine, pour rester sous le plafond des clients MCP (40 outils) :

| Outil | Domaine | Lots |
|---|---|---|
| plus_cycle | cycles | 1 |
| plus_wiki | pages et wiki, bases de données dans les pages | 6, 7, 8, 12 |
| plus_work | tâches : modèles, récurrence, temps passé, actions en masse | 2, 3, 5 |
| plus_project | projets : pilotage, demandes entrantes, clients, équipes, portefeuille, journal d'audit, automatisations, GitHub | 4, 9, 10, 11 |

**Diagrammes Mermaid dans une page** : pas d'action dédiée. Le source s'écrit dans `description_html`
(outil officiel `page`, `create` ou `update`) en bloc de code `language-mermaid` ; l'éditeur l'affiche
en diagramme et l'API le relit tel quel :

```html
<pre><code class="language-mermaid">flowchart LR
  A[Demande] --> B{Validée ?}
  B -->|Oui| C[Livraison]</code></pre>
```

Le nom du fichier est celui de l'outil (`plane_mcp/plus/plus_work.py`). Une ligne par outil ci-dessous,
avec toutes ses actions (vérifié par `tests/test_docs.py`) :

| Outil | Actions |
|---|---|
| `plus_cycle` | `list_active` · `start` · `stop` · `daily_progress` · `get_settings` · `update_settings` |
| `plus_wiki` | `tree` · `project_tree` · `shared_with_me` · `children` · `breadcrumb` · `move` · `list_shares` · `share` · `unshare` · `version_list` · `version_get` · `version_compare` · `version_restore` · `diagram_list` · `diagram_get` · `search` · `page_stats` · `space_stats` · `export_pages` · `database_list` · `database_get` · `database_create` · `database_update` · `database_delete` · `database_column` · `database_column_delete` · `database_row` · `database_row_delete` · `database_export` · `database_import` |
| `plus_work` | `template_list` · `template_use` · `project_from_template` · `template_save_workitem` · `template_save_page` · `template_save_project` · `recurring_list` · `recurring_create` · `recurring_update` · `recurring_delete` · `timesheet_issue_logs` · `timesheet_log` · `timesheet_week` · `timesheet_project_week` · `timesheet_submit` · `timesheet_withdraw` · `timesheet_approvals` · `timesheet_submission` · `timesheet_approve` · `timesheet_reject` · `timesheet_reopen` · `export_kinds` · `export_create` · `export_list` · `export_status` · `export_download` · `bulk_update` · `bulk_archive` · `bulk_delete` · `dependency_graph` |
| `plus_project` | `states` · `state_create` · `state_update` · `state_delete` · `projects` · `project_set` · `overview` · `updates` · `update_post` · `update_edit` · `update_delete` · `comments` · `comment_add` · `comment_delete` · `intake_form_list` · `intake_form_create` · `intake_form_update` · `intake_form_delete` · `intake_email_get` · `intake_email_update` · `intake_email_poll` · `intake_requester` · `customer_contact` · `customer_for_workitem` · `team_list` · `team_get` · `team_create` · `team_update` · `team_delete` · `initiative_overview` · `initiative_update_post` · `dashboard_share` · `release_changes` · `release_notes_draft` · `release_set_projects` · `release_comment` · `release_link` · `audit_list` · `audit_settings` · `automation_catalog` · `automation_list` · `automation_save` · `automation_toggle` · `automation_delete` · `automation_runs` · `github_repos` · `github_link` · `github_update` · `github_unlink` · `github_deliveries` · `github_workitem` |
