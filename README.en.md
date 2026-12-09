<p align="center">
  <img src="site/public/logo.png" width="116" alt="SOAR DevFlow Logo">
</p>

<h1 align="center">SOAR DevFlow</h1>
<h3 align="center">Process Management &amp; Technical Documentation Workflow for Large Projects</h3>

<p align="center">
  <a href="https://www.soar-lab.org/">
    <img src="site/public/institutions.png" width="440" alt="Nanjing University · SOARLAB@NJU">
  </a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-147d70?style=flat-square" alt="License: MIT"></a>
  <a href="https://soar-lab.org/soar-devflow/en/"><img src="https://img.shields.io/badge/Website-soar--lab.org%2Fsoar--devflow-2563eb?style=flat-square" alt="Website"></a>
  <a href="skills/"><img src="https://img.shields.io/badge/Format-Agent%20Skills-7c3aed?style=flat-square" alt="Agent Skills"></a>
  <a href="https://github.com/NJU-SOARLAB/soar-devflow/actions/workflows/ci.yml"><img src="https://github.com/NJU-SOARLAB/soar-devflow/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
</p>

<p align="center">
  <a href="README.md">中文</a> &nbsp;·&nbsp;
  <a href="https://soar-lab.org/soar-devflow/en/">Website</a> &nbsp;·&nbsp;
  <a href="https://soar-lab.org/soar-devflow/en/guide/live-demo.html">Live Board Demo</a> &nbsp;·&nbsp;
  <a href="#for-ai-coding-agents">Setup Instructions for Coding Agents</a>
</p>

---

Coding agents are great for quick prototypes, but large multi-week repositories with dozens of modules and multiple contributors usually run into three practical headaches:

1. **"Done" stops meaning done.** An agent writes code, runs one happy-path script, and claims the task is finished—long before edge cases or hardware tests are checked. Meanwhile, scattering `PLAN_x.md` and `NOTES_y.md` files into the repo turns the tree into a graveyard within two weeks.
2. **Schedules stop making sense.** An agent may finish coding in two hours, while human code review, lab bench access, or integration testing takes three days. Putting both on a single timeline makes Gantt charts useless.
3. **Result docs either rot or cost too much to maintain.** Sprint chatter drowns out durable technical documentation—yet maintaining a full static docs website is overkill for fast-moving research or internal repos where authors and readers are roughly the same group.

**SOAR DevFlow** grew out of vibe coding complex robotics systems at **SOARLAB (Nanjing University)**. It packages our day-to-day workflow into three reusable **Agent Skills** plus straightforward Python/Node scripts:

<p align="center">
  <img src="site/public/architecture-en.png" width="920" alt="SOAR DevFlow Workflow for Large Projects">
</p>

- **Process tracking in Feishu / Lark (`soar-devflow-tasks`)**: Real features get a native task and one dedicated task doc (recording original user requests, commit hashes, test outputs, and remaining human checks); tiny fixes append to a single rolling log. A sync script mirrors tasks into a Base table, embeds an interactive HTML5 Kanban + **dual-timeline Gantt** (AI coding hours vs. human review days) right inside the project overview doc, and lets agents post non-duplicate delivery summaries to group chat.
- **Technical docs & result management—two modes, always separated from process logs (`soar-devflow-docs`)**:
  - **Mode A · Dedicated Docs Site (`vitepress`)**: Best for **large open-source projects or external products where readers far outnumber authors**. Maintain tutorials, design references, and specs in `docs/site/` with templates, auto-annotated Playwright screenshots, and pre-commit gates; selected design docs can be exported straight to Feishu from the same Markdown source.
  - **Mode B · Local Markdown + Feishu Result-Doc Tree (`feishu-wiki`)**: Best for **research or internal engineering repos** where running a dedicated static website is too heavy. Keep clean versioned Markdown in the repo (e.g., `docs/`) synced to a **separate Feishu Wiki result tree** that stays strictly isolated from the process task tree (never mixing durable reports into task tickets or sprint logs into result docs), verified automatically by `check_docs.py`.

> During initial setup, your agent explicitly asks which result-documentation mode fits your project—and you can combine or enable modules independently.

---

## Quickest Way to Start

Paste the following prompt directly into **Claude Code, Codex, Antigravity, or Cursor** inside your project. Your agent will read the setup instructions at the bottom of this file, ask a few quick questions, and set everything up for you:

```text
Please read https://github.com/NJU-SOARLAB/soar-devflow/blob/main/README.en.md
(including the Setup Instructions for Coding Agents at the bottom), ask me about my
project preferences, and install, configure, and verify SOAR DevFlow in this repository.
```

Want to try the interactive Kanban + dual-timeline Gantt board in your browser first? Visit the website:
👉 **[https://soar-lab.org/soar-devflow/en/](https://soar-lab.org/soar-devflow/en/)**

### What's Inside

- **`skills/soar-devflow-setup`**: Interactive onboarding that asks whether to use a VitePress docs site or Local Markdown + Feishu Wiki result tree, plus one-command scripts to create Feishu boards/overview/result trees and VitePress starters.
- **`skills/soar-devflow-tasks`**: Process-management rules, task creation, native-task-to-Base sync, embedded HTML5 board/Gantt renderer, completed-section auto-folding, group chat delivery notifier, dual-tree isolation rules, and Markdown-to-Feishu XML converter.
- **`skills/soar-devflow-docs`**: Technical documentation workflow supporting both `vitepress` and `feishu-wiki` modes, tutorial & reference templates, headless browser screenshot & numbered-badge tool, and the unified `check_docs.py` gatekeeper.

Your project's own board IDs and docs settings live in `.soar-devflow/` inside your repository (no credentials—authentication stays in `lark-cli` on your machine).

---

<a id="for-ai-coding-agents"></a>
<!-- AGENT_BOOTSTRAP_START -->

## For AI Coding Agents: Setup Instructions

When a user gives you this repository link and asks you to set up **SOAR DevFlow**:

1. **Clone to a local cache**: Clone `https://github.com/NJU-SOARLAB/soar-devflow` into `~/.cache/soar-devflow` (do not nest inside the user's tracked Git repo). Read `skills/soar-devflow-setup/SKILL.md` and `skills/soar-devflow-setup/references/interview-questions.md`.
2. **Check the environment first**: Inspect `git status`, `AGENTS.md`/`CLAUDE.md`, `docs/site/`, `docs/`, `.soar-devflow/`, and tool versions (`python3 >= 3.10`, `node >= 18` only if using VitePress or screenshots, and `lark-cli` if using Feishu/Lark). Never read, print, or commit credentials.
3. **Ask concise setup questions (1–2 turns max — always ask the result-docs mode!)**:
   - **Process management**: Enable Feishu/Lark tasklist + Base + HTML5 board/Gantt?
   - **Result / technical docs mode (Required)**:
     - `vitepress` (**Dedicated docs site**): best for **large open-source or public projects where readers >> authors** (`docs/site/`).
     - `feishu-wiki` (**Local Markdown + Feishu Wiki result tree**): best for **research or internal projects** where a separate docs site is too heavy; keeps durable technical docs in a **separate Feishu Wiki tree strictly isolated from the process task overview**.
     - `none`: process management only.
   - **Project identity**: Project name, task ID prefix (e.g. `CORE`, `BOT`), skill install location (`workspace` vs `global`).
   - **If Process enabled**: `lark-cli` profile, auto-create vs. existing IDs, domain sections, project stages, optional Wiki `space_id`/`parent_node_token`, optional group `chat_id` (`oc_...`).
   - **If `vitepress` chosen**: languages (`zh`, `en`, or `zh,en`), VitePress `base` path, optional dev server URL for automated screenshots.
   - **If `feishu-wiki` chosen**: local Markdown source directory (default `docs`), Feishu result-tree root title (default `<Project> 技术文档与研究成果`), and placement (default sibling of process overview under the project hub, or a separate `docs_space_id` — never nested under the process overview or task docs).
4. **Install skills & initialize**:
   - Run `install_skills.py --target <repo> --scope workspace --mode copy`.
   - For Feishu process management: put `"docs_mode": "vitepress" | "feishu-wiki" | "none"` in `/tmp/soar-devflow-init.json`, run `init_feishu_project.py --spec /tmp/soar-devflow-init.json --dry-run` first, get user approval, then run without `--dry-run`. If initial sync returns `next_run_updates_links: true`, wait a few seconds and run `sync_tasks.py --allow-create-overview --seed-process-fields` once more.
   - For `vitepress`: run `init_docs_site.py --target <repo> --title "<Title>" --languages <langs> --base <base>`.
   - For standalone/existing-repo `feishu-wiki`: run `init_feishu_docs.py --target <repo> --project "<Title>" --local-docs-dir docs --dry-run`, confirm, then run live.
   - Append `templates/AGENTS.snippet.md` to `AGENTS.md` without overwriting existing project rules.
5. **Verify & report**: Run `sync_tasks.py --dry-run` (if process enabled), `check_docs.py --check` (for both `vitepress` and `feishu-wiki`), and `npm install && npm run build` inside `docs/site/` (only for `vitepress`). Report created files, Feishu URLs (both process overview and result-doc tree), and test results honestly.

<!-- AGENT_BOOTSTRAP_END -->

---

## License

[MIT](LICENSE) © 2026 SOARLAB, Nanjing University
