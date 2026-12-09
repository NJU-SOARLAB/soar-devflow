---
translationKey: guide/docs-craft
sourceRevision: 3
---

# Result Docs & Tutorials

Left to their own devices, coding agents either produce fluffy documentation—where beginners cannot tell what to click and engineers cannot find the implementing file—or push fast-moving research teams into maintaining a heavy static website nobody wants to babysit. `soar-devflow-docs` supports two result-documentation modes (**dedicated VitePress site** vs. **Local Markdown + separate Feishu Wiki result tree**) backed by one shared writing discipline and automated gatekeeper.

## Choose a Mode and Split Docs by Reader Intent {#taxonomy}

During setup, pick the mode that matches your audience ratio (stored as `mode` in `.soar-devflow/docs.json`), then organize technical docs into three clear categories:

- **`vitepress` (Dedicated Docs Site)**: Best for **large open-source projects, public products, or repos where readers far outnumber authors**. All technical docs live under `docs/site/` with bilingual sync, local search, and automated screenshots.
- **`feishu-wiki` (Local Markdown + Feishu Result-Doc Tree)**: Best for **research or internal engineering repos**. Keep clean versioned Markdown in the repository (e.g. `docs/`) synced to a **dedicated Feishu Wiki result tree** that stays strictly separate from the process task overview—never bury durable design docs inside task tickets or mix sprint logs into the result tree.

```mermaid
flowchart TD
  Choice["Result-Docs Mode (.soar-devflow/docs.json)"]
  VP["mode: vitepress<br/>Static Docs Site (docs/site/)<br/>Large open-source / readers &gt;&gt; authors"]
  FW["mode: feishu-wiki<br/>Local docs/ + Separate Feishu Tree<br/>Research &amp; internal (isolated from tasks)"]
  Guide["guide/ Tutorials<br/>How do I do X step by step?"]
  Ref["reference/ Design &amp; Reports<br/>How does it work? Benchmarks &amp; limits?"]
  Spec["spec/ Specifications<br/>Exact schemas, protocols &amp; parameters?"]

  Choice --> VP & FW
  VP & FW --> Guide & Ref & Spec
  Guide -.->|Want internals? Link to| Ref
  Ref -.->|Want step-by-step? Link to| Guide
```

| Category | Reader | How to Write It |
| --- | --- | --- |
| **Tutorials `guide/`** | First-time users, operators, new teammates | Numbered task steps; every step states what to run or click and **what result you should see**, paired with numbered UI screenshots |
| **Design Docs & Reports `reference/`** | Engineers debugging, reviewing logic, or checking benchmark data | Scope & non-goals up front, equations, Mermaid diagrams or result plots, parameter tables with config paths, source file locations, and how to verify |
| **Specs `spec/`** | Cross-module or cross-team integrators | Exact field definitions, state transitions, error codes, and explicit `{#id}` heading anchors for stable links |

## Practical Templates & Fact-Checking Rules {#templates}

Ready-to-use templates live under `skills/soar-devflow-docs/references/` and apply to both `vitepress` and `feishu-wiki` projects:

- **7-Part Tutorial Structure**: One-paragraph intro → What you will learn → Prerequisites → UI overview (annotated screenshot + numbered legend) → Step-by-step instructions (with expected output) → Advanced tips → Troubleshooting table → Links to design docs.
- **8-Part Reference Structure**: Goals & non-goals → Models & equations → Dataflow / state diagrams → Parameter table (with source file paths) → Code locations → How to reproduce & verify → Known limits & common misreadings → Audit notes (any mismatch between old docs and current code noted plainly).

Four ground rules keep agent-written docs trustworthy:
1. **Check the code first**: Verify every default value, CLI flag, and file path against current source files instead of guessing from memory;
2. **State limits plainly**: If something is approximate or untested, say so—never describe "wired up" as "verified";
3. **Leave sprint logs out**: Meeting notes, task IDs, and scope changes belong in Feishu process task docs; technical pages describe how the system works today;
4. **Never cross-contaminate Feishu trees** (`feishu-wiki` mode): Durable architecture notes and research reports belong strictly in the result-doc tree, updated in place to preserve comments and stable `/wiki/` URLs—never buried inside task tickets.

## Automated Web Screenshots with Numbered Callouts {#screenshots}

In `vitepress` mode (or any project with a Web UI), re-taking twenty screenshots by hand after a UI tweak is painful. `capture_shots.mjs` lets you declare what to capture in JSON so Playwright opens your app, highlights target elements, and draws ①②③ badges automatically:

1. Declare the route, viewport, theme, and callout selectors in `docs/site/shots/<page>.json`:
   ```json
   [
     {
       "id": "dashboard-overview",
       "page": "/dashboard",
       "viewport": [1440, 900],
       "theme": "dark",
       "annotate": [
         { "selector": "#run-btn", "label": "1" },
         { "selector": "#status-bar", "label": "2", "badge": "left" }
       ]
     }
   ]
   ```
2. Capture or refresh images in one command (saved to `public/shots/<id>.png`):
   ```bash
   node .agents/skills/soar-devflow-docs/scripts/capture_shots.mjs \
     --upstream http://127.0.0.1:5173 --only dashboard-overview
   ```
3. **Safe against live dev servers**: A local proxy forwards `GET`/`HEAD` requests while blocking every `POST`/`PUT`/`DELETE` request locally, so taking screenshots against a running app cannot accidentally trigger actions or mutate state. Callout badges also attach cleanly above open `<dialog>` modals.

## Automated Pre-Commit Docs Checks (`check_docs.py`) {#gates}

Run `check_docs.py --check` before committing or in CI—it dispatches automatically based on `mode` in `.soar-devflow/docs.json`:

- **`vitepress` mode checks**:
  - **Unclosed angle brackets**: Catches bare placeholders like `<stage>` in prose before VitePress fails the Vue build;
  - **Broken links & missing images**: Verifies every internal link, `#anchor`, and `/public/...` image actually exists;
  - **Bilingual alignment** (when multiple languages are enabled): Confirms paired pages share matching `sourceRevision` numbers and identical `{#anchor}` headings, blocking `@include` shortcuts;
  - **Empty stubs & single-source discipline**: Rejects under-length pages, visual-free guides/references, stray Markdown files, and verbatim README copies.
- **`feishu-wiki` mode checks**:
  - **Strict process/result tree isolation**: Cross-checks sibling `.soar-devflow/tasks.json` and `task_documents.json` to guarantee neither the result-doc root nor any registered result doc collides with or nests inside the process overview or any task doc;
  - **Local source & figure integrity**: Confirms every registered local Markdown file exists, is non-empty, lives inside `local_docs_dirs`, has no duplicate registration, and has no missing relative image paths.

## Further Reading

- Full `.soar-devflow/docs.json` options for both modes: [Configuration Reference](../reference/config-schema.md#docs-json)
- How process task trees and Feishu result trees stay separated: [Process Management](./task-workflow.md#truth-sources)
