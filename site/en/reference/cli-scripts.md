---
translationKey: reference/cli-scripts
sourceRevision: 4
---

# CLI Scripts Reference

All Python scripts run on the standard library in Python 3.10+ (zero `pip` packages needed) and print JSON output so both humans and coding agents can read results cleanly. Web screenshot capture runs on Node.js and imports Playwright only when taking screenshots.

```mermaid
flowchart LR
  Setup["Setup &amp; Init<br/>install_skills · init_feishu_project · init_docs_site · init_feishu_docs"]
  Tasks["Daily Process Sync<br/>create_task · sync_tasks · render_overview · reconcile_sections · notify_delivery · export_feishu"]
  Docs["Docs Gate &amp; Screenshots<br/>check_docs · capture_shots · readonly_preview"]
  Scan["Pre-Release Scan<br/>privacy_scan.py"]

  Setup --> Tasks & Docs
  Tasks & Docs --> Scan
```

## Setup & Initialization Scripts {#setup-scripts}

- **`skills/soar-devflow-setup/scripts/install_skills.py`**
  Copies or symlinks the 3 skills into `.agents/skills/` (plus `.claude/skills/` symlinks) or `~/.agents/skills/`.
  - Common flags: `--target PATH`, `--scope workspace|global`, `--mode copy|symlink`, `--relative` (portable relative symlinks in monorepos), `--no-claude-link`
- **`skills/soar-devflow-setup/scripts/init_feishu_project.py`**
  Creates a Feishu/Lark tasklist, domain sections, Base table, 5 Kanban/Gantt views, process overview doc, and `<PREFIX>-00` minor-fix rolling task, then writes `.soar-devflow/` config files. When `--docs-mode feishu-wiki` is passed, it also creates a sibling Feishu Wiki result-doc tree and writes `.soar-devflow/docs.json`.
  - `--spec PATH`: Load setup parameters from JSON
  - `--docs-mode vitepress|feishu-wiki|none`: Select result-documentation mode (with `--docs-root-title`, `--docs-space-id`, `--docs-parent-node-token`, `--local-docs-dir` for `feishu-wiki`)
  - `--dry-run`: **Print planned remote resources without creating anything**
  - `--skip-initial-sync`: Skip running the first sync immediately after creation
- **`skills/soar-devflow-setup/scripts/init_docs_site.py`**
  Generates a VitePress docs site pre-configured with local search, Mermaid, math, and image zoom, plus a `mode: "vitepress"` `.soar-devflow/docs.json` (best for large open-source repos where readers >> authors).
  - Common flags: `--target PATH`, `--title TEXT`, `--languages zh|zh,en`, `--base /docs/`, `--site-dir docs/site`
- **`skills/soar-devflow-setup/scripts/init_feishu_docs.py`**
  Bootstraps a standalone **Feishu Wiki result-doc tree** (`mode: "feishu-wiki"`) for existing repositories or docs-only setups, automatically reading sibling `tasks.json` to block nesting under the process overview or any task doc.
  - Common flags: `--target PATH`, `--project TEXT`, `--title TEXT`, `--space-id ID`, `--parent-node-token TOK`, `--local-docs-dir docs`, `--link-tasks-config`, `--dry-run`

## Process Management Scripts {#task-scripts}

- **`skills/soar-devflow-tasks/scripts/create_task.py`**
  One-shot task creation: checks remote tasks for duplicates, assigns the next `<PREFIX>-NN` ID, creates and moves the dedicated task doc into the process Wiki tree (main tasks under overview, subtasks under parent task, never inside the result tree), creates the native task, mounts the `<task>` block and adjacent link under the active section, and atomically updates `task_documents.json`.
  - Common flags: `--config PATH`, `--title TEXT`, `--section NAME`, `--id ID`, `--parent-guid GUID`, `--start/--due YYYY-MM-DD`, `--user-quote TEXT`, `--dry-run`
- **`skills/soar-devflow-tasks/scripts/sync_tasks.py`**
  Syncs native tasks into Base (parsing `[ID]`, `ID:`, and space-delimited prefixes and backfilling missing doc links from `task_documents.json` or native descriptions), refreshes the HTML5 board/Gantt widget on the process overview page, moves completed task blocks, and fails closed if process overview and result-tree roots collide. Locks by `tasklist_guid` so concurrent worktree runs never create duplicate rows.
  - `--config PATH`: Path to `tasks.json` (auto-discovered if omitted)
  - `--dry-run`: Read remote state and compute diff without writing
  - `--allow-create-overview`: Insert the HTML5 overview block if not yet present
  - `--seed-process-fields`: Fill empty Base process columns from initial seeds without overwriting manual edits
  - `--reconcile-wiki-tree`: Audit and repair Wiki parent nesting for historical task docs
- **`skills/soar-devflow-tasks/scripts/render_overview.py`**
  Called automatically by `sync_tasks.py`, or run directly to render a standalone HTML board from JSON:
  - `--data fixture.json --output overview.html`
- **`skills/soar-devflow-tasks/scripts/reconcile_sections.py`**
  Called by `sync_tasks.py` to move native task blocks between Active and Completed sections on the overview doc, saving a local backup before changes and verifying readback afterward.
- **`skills/soar-devflow-tasks/scripts/notify_delivery.py`**
  Sends a delivery summary to Feishu/Lark group chat; requires `--delivery` and never polls in the background.
  - Common flags: `--config PATH`, `--delivery FILE|-`, `--dry-run`
- **`skills/soar-devflow-tasks/scripts/export_feishu.py`**
  Converts Markdown to Feishu DocxXML (turning Mermaid code blocks into native Feishu whiteboards):
  - `python3 export_feishu.py source.md --output out.xml`

## Result Docs & Screenshot Scripts {#docs-scripts}

- **`skills/soar-devflow-docs/scripts/check_docs.py`**
  Unified documentation gate dispatching on `mode` in `.soar-devflow/docs.json`: in `vitepress` mode it checks broken links, missing images, unclosed angle brackets, bilingual anchor parity, and stub length; in `feishu-wiki` mode it enforces strict separation from the process task tree and validates registered local Markdown files and relative images:
  - `--config PATH`, `--check` (validate only), `--build` (validate then run `npm run build` in `vitepress` mode)
- **`skills/soar-devflow-docs/scripts/capture_shots.mjs`**
  Opens pages in headless Chromium via Playwright to take screenshots with numbered callout boxes from `shots/*.json`:
  - `--config PATH`, `--upstream URL`, `--only id1,id2`, `--list`, `--hook ./custom-hook.mjs`
- **`skills/soar-devflow-docs/scripts/readonly_preview.mjs`**
  Local read-only HTTP proxy used by `capture_shots.mjs` to block non-`GET`/`HEAD` requests against live apps.

## Privacy Check Script {#privacy-scan}

- **`scripts/privacy_scan.py`**
  Scans repository files before open-source release to catch Tailscale addresses, real home paths, private Feishu tenant domains, user/chat IDs, or secret tokens.
  - Common flags: `--root PATH`, `--include-untracked`, `--allow GLOB`, `--json`

## Related Guides

- See [Process Management](../guide/task-workflow.md#daily-loop) for daily task syncs and [Result Docs & Tutorials](../guide/docs-craft.md#gates) for mode selection, writing, and checks.
