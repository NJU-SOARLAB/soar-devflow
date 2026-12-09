---
translationKey: guide/quickstart
sourceRevision: 3
---

# Quickstart

There are two ways to set up **SOAR DevFlow** in your repository: paste the GitHub link to your coding agent and answer a few setup questions, or run the CLI commands directly. Process management and result documentation are independent—and during initial onboarding, your agent always asks whether you prefer a **dedicated VitePress docs site** (ideal for large open-source projects where readers far outnumber authors) or **Local Markdown + a separate Feishu Wiki result tree** (ideal for research or internal repos where keeping a static site up is overkill).

## Option 1: Let Your Coding Agent Set It Up {#agent-setup}

Open **Claude Code, Codex, Antigravity, or Cursor** in your project folder and send:

```text
Please read https://github.com/NJU-SOARLAB/soar-devflow/blob/main/README.en.md
(including the Setup Instructions for Coding Agents at the bottom), ask me about my
project preferences, and install, configure, and verify SOAR DevFlow in this repository.
```

Your agent will walk through these steps:

```mermaid
sequenceDiagram
  actor Human as You
  participant Agent as Coding Agent
  participant Repo as Your Repository
  participant Cloud as Feishu / Lark (Optional)

  Human->>Agent: Share GitHub link & ask to configure
  Agent->>Repo: Check Git, Python, Node, and lark-cli versions
  Agent->>Human: Ask preferences (project name, process module, docs site vs. Feishu result tree)
  Human->>Agent: Confirm preferences
  Agent->>Repo: Install 3 skills into .agents/skills & .claude/skills
  Agent->>Human: Run init --dry-run to preview remote boards, overview & result tree
  Human->>Agent: Approve creation
  Agent->>Cloud: Create tasklist, Base table, 5 views, overview doc & optional separate result tree
  Agent->>Repo: Write .soar-devflow/*, docs/site/* (or docs.json) & append AGENTS.md note
  Agent->>Human: Run verification checks and report all links
```

Before creating anything in your Feishu/Lark workspace, the agent runs `--dry-run` first so you can review the planned boards and documents. Existing rules in your `AGENTS.md` are left untouched.

## Option 2: Manual CLI Setup {#manual-setup}

If you prefer running each step directly from your terminal:

1. **Clone into a cache directory and install the skills**:
   ```bash
   git clone https://github.com/NJU-SOARLAB/soar-devflow.git ~/.cache/soar-devflow
   python3 ~/.cache/soar-devflow/skills/soar-devflow-setup/scripts/install_skills.py \
     --target /path/to/your-repo \
     --scope workspace \
     --mode copy
   ```
   - Use `--scope global` if you want the skills installed once under `~/.agents/skills/` for every repo on your machine.
   - This creates `.agents/skills/soar-devflow-{setup,tasks,docs}` plus `.claude/skills/` symlinks.

2. **Initialize Feishu / Lark Process Management (Optional — preview with `--dry-run` first)**:
   Make sure the official `lark-cli` (`npx @larksuite/cli@latest install`) is installed and logged in, then run (pass `--docs-mode feishu-wiki --local-docs-dir docs` if you want a separate Feishu Wiki result tree created in the same step):
   ```bash
   python3 .agents/skills/soar-devflow-setup/scripts/init_feishu_project.py \
     --project "Nova Stack" \
     --prefix NOV \
     --docs-mode vitepress \
     --sections "架构与内核,核心算法,接口与工具,验证与发布" \
     --stages "阶段一·架构基线,阶段二·核心功能,阶段三·集成验收,日常·滚动维护" \
     --dry-run
   ```
   Once the preview looks right, re-run without `--dry-run` (add `--space-id`, `--parent-node-token`, or `--chat-id` if placing docs in a specific Wiki space or enabling group chat notices). The script writes `.soar-devflow/tasks.json`, `task_documents.json`, optional `notifications.json`, and in `feishu-wiki` mode also creates the sibling result-doc tree plus `.soar-devflow/docs.json`.

3. **Initialize Result Documentation (Choose One Based on Project Scale)**:
   - **Option A · Dedicated VitePress Docs Site** (large open-source or public projects where readers >> authors):
     ```bash
     python3 .agents/skills/soar-devflow-setup/scripts/init_docs_site.py \
       --target /path/to/your-repo \
       --title "Nova Stack" \
       --languages zh,en \
       --base /docs/
     ```
     This scaffolds `docs/site/` (pre-configured with local search, Mermaid diagrams, KaTeX math, click-to-zoom images, and sample pages) along with a `mode: "vitepress"` `.soar-devflow/docs.json`.
   - **Option B · Local Markdown + Feishu Result-Doc Tree** (research or internal repos; run standalone or when migrating an existing repo):
     ```bash
     python3 .agents/skills/soar-devflow-setup/scripts/init_feishu_docs.py \
       --target /path/to/your-repo \
       --project "Nova Stack" \
       --local-docs-dir docs \
       --dry-run
     ```
     The script reads sibling `tasks.json`, places the result-doc root as a sibling of the process overview (never nested underneath it), and writes a `mode: "feishu-wiki"` `.soar-devflow/docs.json`.

4. **Append a short note to `AGENTS.md`**:
   Copy the few lines from `~/.cache/soar-devflow/templates/AGENTS.snippet.md` into the end of your repo's `AGENTS.md` so future agent sessions know where `.soar-devflow/` lives.

## Verify Everything Works {#verification}

Run the read-only verification commands from your project root:

```bash
# 1. Check Feishu process connectivity & config without modifying data
python3 .agents/skills/soar-devflow-tasks/scripts/sync_tasks.py --dry-run

# 2. Validate result documentation (works for both vitepress and feishu-wiki modes)
python3 .agents/skills/soar-devflow-docs/scripts/check_docs.py --check

# 3. Only in vitepress mode: verify the static site production build
cd docs/site && npm install && npm run build
```

## Troubleshooting {#troubleshooting}

| Symptom | Cause | Fix |
| --- | --- | --- |
| `sync_tasks.py` outputs `next_run_updates_links: true` | Newly created Base rows take a few seconds to index on the server | Normal behavior; wait a few seconds and run `sync_tasks.py` once more to wire task links |
| `lark-cli` reports not logged in | Profile has not completed user login or name does not match | Run `lark-cli` login and check `profile` in `.soar-devflow/tasks.json` |
| `check_docs.py` reports unclosed tag like `<stage>` | VitePress compiles Markdown as Vue templates, treating bare `<stage>` as HTML | Wrap placeholders in backticks like `` `<stage>` `` |
| `check_docs.py` or `init_feishu_docs.py` reports process/result tree collision | Result-doc root or parent points to the process overview or a task doc | Place the result-doc root as a sibling under the project hub or in a separate Wiki space |
| `npm run build` fails with missing package | Frontend packages not installed in `docs/site/` yet (`vitepress` mode only) | Run `npm install` inside `docs/site/` |

## Next Steps

- See how day-to-day task tracking, schedules, and chat notices work: [Process Management](./task-workflow.md#truth-sources)
- See how to pick between a docs site and a Feishu result tree, write tutorials, and run gates: [Result Docs & Tutorials](./docs-craft.md#taxonomy)
