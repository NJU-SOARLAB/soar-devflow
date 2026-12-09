---
translationKey: reference/architecture
sourceRevision: 3
---

# Workflow & Design Internals

## Goals & Non-Goals {#overview}

SOAR DevFlow is built to keep large agent-assisted projects orderly without deploying an extra server or adopting heavy enterprise software. It combines **three standard Agent Skills** with **dependency-free Python and Node scripts** so coding agents track progress accurately, respect human review boundaries, and keep durable result docs cleanly separated from process logs.

![SOAR DevFlow Large-Project Workflow](/architecture-en.png)

- **What it handles**: One-way sync from native Feishu/Lark tasks to Base tables, embedded HTML5 Kanban + dual-timeline Gantt views, group chat delivery summaries, plus two first-class result-documentation modes—a **VitePress static docs site** (for large open-source repos where readers >> authors, complete with templates, automated Playwright screenshots, and gates) or **Local Markdown + a separate Feishu Wiki result tree** (for research and internal projects, strictly isolated from process task docs).
- **What it intentionally avoids**: Background polling daemons, storing credentials in Git, or replacing human sign-off on UX and hardware testing.

## Where Files Are Stored {#config-separation}

So one installation works cleanly across multiple repositories, files are kept in three places according to their role:

| What | Where It Lives | Committed to Your Git Repo? |
| --- | --- | --- |
| **Reusable skills & scripts** (`soar-devflow`) | `.agents/skills/` or `~/.agents/skills/` | Optional (workspace copy or global install) |
| **Your project's config** (Feishu board IDs, stages, result-docs mode & paths) | `.soar-devflow/` in your project repo | **Yes** (shared by teammates & agents) |
| **Login tokens & sent-message log** | `lark-cli` local store & `~/.local/state/soar-devflow/` | **Never** |

## How the Scripts Fit Together {#dataflow}

```mermaid
flowchart TD
  subgraph Init["Initial Setup (soar-devflow-setup)"]
    Q["Agent Asks Setup Questions<br/>(Includes Docs Site vs. Feishu Result Tree)"] --> Dry["init_feishu_project --dry-run"]
    Dry --> Boot["Create Tasklist / Base / 5 Views / Process Overview<br/>(+ Sibling Result Tree when feishu-wiki)"]
    Q -->|Open-source / readers &gt;&gt; authors| SiteInit["init_docs_site Scaffolds VitePress"]
    Q -->|Standalone / existing repo Feishu results| WikiInit["init_feishu_docs Creates Separate Result Tree"]
  end

  subgraph Daily["Day-to-Day Development"]
    Code["Write Code &amp; Run Tests<br/>Commits prefixed with Task ID"] --> DocUp["Update Process Task Doc<br/>&amp; Update Docs Site or Separate Result Tree"]
    DocUp --> Sync["sync_tasks.py<br/>Sync Base · Refresh Board/Gantt · Fold Completed"]
    DocUp --> Gate["check_docs.py --check<br/>VitePress Gates OR Feishu Result/Process Isolation"]
    Sync --> Notify["notify_delivery.py<br/>Verify Status &amp; Post Summary to Group Chat"]
  end

  Boot --> Daily
  SiteInit --> Daily
  WikiInit --> Daily
```

## Safeguards Against Data Loss & Bad Writes {#safety}

Scripts that touch shared team docs and tables must be conservative:

1. **Native tasks own completion state**: `sync_tasks.py` mirrors title, assignee, dates, dependencies, and completion from native tasks into Base while leaving manual Base columns (priority, stage, hour estimates, notes) untouched. Rows removed from a tasklist are never deleted automatically.
2. **Hard isolation between process and result trees**: `init_feishu_project.py`, `init_feishu_docs.py`, `sync_tasks.py`, and `check_docs.py` enforce that the Feishu result-doc root and registered result pages never collide with or nest inside the process overview or any task doc.
3. **Stop on stalled pagination**: If task, section, or Base pagination returns a repeated or empty token, sync aborts immediately instead of writing a truncated snapshot.
4. **Two-step linking for new rows**: Newly inserted Base rows return `next_run_updates_links: true` first so record-link columns (`前置任务`, `父任务`) are populated only after Base finishes indexing.
5. **Backup before moving doc sections**: `reconcile_sections.py` saves a local JSON backup of the overview doc before moving completed task blocks, then re-reads the document to verify zero lost tasks or links.
6. **No fake or duplicate chat notices**: `notify_delivery.py` refuses `"completed"` notices while the native task is open, records a unique UUID on disk before sending so retries never double-post, and pauses for manual check if a send stays ambiguous for over 50 minutes.

## Code Layout & Running Tests {#verification}

All Python scripts use only the Python 3.10+ standard library:

- `skills/soar-devflow-setup/scripts/`: Skill installer, Feishu process + result-tree creator, standalone Feishu result-tree initializer, and VitePress site generator;
- `skills/soar-devflow-tasks/scripts/`: Task creator, task sync, HTML5 board/Gantt renderer, overview section mover, chat notifier, and Markdown-to-Feishu XML converter;
- `skills/soar-devflow-docs/scripts/`: Unified docs checker (supporting both `vitepress` and `feishu-wiki`), local read-only proxy, and Playwright screenshot tool;
- `scripts/privacy_scan.py`: Scans text files for accidental private URLs, home paths, or tokens before publishing.

Run the test suite locally:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/privacy_scan.py
python3 skills/soar-devflow-docs/scripts/check_docs.py --config site/docs.config.json --check
```

To set up SOAR DevFlow in your own repository, start with [Quickstart](../guide/quickstart.md#agent-setup).
