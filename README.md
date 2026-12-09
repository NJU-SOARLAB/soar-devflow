<p align="center">
  <img src="site/public/logo.png" width="116" alt="SOAR DevFlow Logo">
</p>

<h1 align="center">SOAR DevFlow</h1>
<h3 align="center">面向大项目开发的进度管理与技术文档工作流</h3>

<p align="center">
  <a href="https://www.soar-lab.org/">
    <img src="site/public/institutions.png" width="440" alt="Nanjing University · SOARLAB@NJU">
  </a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-147d70?style=flat-square" alt="License: MIT"></a>
  <a href="https://soar-lab.org/soar-devflow/"><img src="https://img.shields.io/badge/Website-soar--lab.org%2Fsoar--devflow-2563eb?style=flat-square" alt="Website"></a>
  <a href="skills/"><img src="https://img.shields.io/badge/Format-Agent%20Skills-7c3aed?style=flat-square" alt="Agent Skills"></a>
  <a href="https://github.com/NJU-SOARLAB/soar-devflow/actions/workflows/ci.yml"><img src="https://github.com/NJU-SOARLAB/soar-devflow/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
</p>

<p align="center">
  <a href="README.en.md">English</a> &nbsp;·&nbsp;
  <a href="https://soar-lab.org/soar-devflow/">文档网站</a> &nbsp;·&nbsp;
  <a href="https://soar-lab.org/soar-devflow/guide/live-demo.html">在线看板演示</a> &nbsp;·&nbsp;
  <a href="#for-ai-coding-agents">给 Agent 的自动配置说明</a>
</p>

---

用 Coding Agent 写小工具很快，但一旦项目变大——几十个模块、多人多 Agent 同时改、一干好几周——往往会遇到三个头疼问题：

1. **真假完成分不清**：Agent 改完代码跑通一个小例子就敢报“已完成”，其实离真正能用还差很远；每接一个任务往代码库塞一篇 `PLAN.md`、`SUMMARY.md`，过两周连自己都分不清哪篇是最新的。
2. **排期算不到一块去**：AI 写代码只要一两个小时，但人去审方案、上真机验证、等外部联调可能要排两三天，混在一张表里根本没法看进度。
3. **成果文档难沉淀、过程与结果混成一锅粥**：仓库里堆满过期的过程流水，真正有用的教程、原理与实验结论散落各处；而并非所有项目都适合维护一套独立文档站，科研或内部项目硬上静态站点往往成本过高。

**SOAR DevFlow** 是南京大学 SOARLAB 在做机器人复杂系统 Vibe 开发时磨出来的一套工作流，把**过程管理**和**结果文档管理**清晰拆开、又能顺手串起来：

<p align="center">
  <img src="site/public/architecture-zh.png" width="920" alt="SOAR DevFlow 大项目开发管理与文档工作流">
</p>

- **过程管理留在飞书，清清楚楚**：大需求建飞书任务，日常小修统一记一条滚动日志。每个任务配一篇文档，记清楚需求原话、改了哪个 commit、测了什么、还差什么人工确认。脚本会自动同步到多维表格，并在汇总页嵌入交互式看板和**双时间轴甘特图**（把「AI 开发时间」和「人工验收时间」分开看）；做完还能往群里发一条交付通知。
- **结果文档按项目体量二选一，与过程管理严格隔离**：
  - **模式 A · 独立文档站（`vitepress`）**：适合**大型开源项目、对外产品或读者远大于作者**的场景。代码库 `docs/site/` 单源维护上手教程、原理说明与接口规范，配套写作模板、自动网页截图标号工具与构建前自动门禁；精选架构文档可从同一源稿直接导入飞书。
  - **模式 B · 本地 Markdown + 飞书结果文档树（`feishu-wiki`）**：适合**科研课题、内部研发或快速迭代项目**（独立文档站构建与维护成本过高）。仓库保留简洁的本地 Markdown 源稿，在飞书知识库维护一棵**与过程管理树平级独立的结果文档树**（严禁把长期技术文档塞进任务单，也严禁把过程流水挂进结果树），由检查脚本自动校验隔离红线与本地源稿完整性。

> 飞书过程管理和结果文档模块（`vitepress` 或 `feishu-wiki`）可按需组合启用，首次配置时 Agent 会先询问你的偏好。

---

## 怎么开始用？

最省事的办法：不用自己翻配置文档，直接把下面这句话发给你的 **Claude Code / Codex / Antigravity / Cursor**。它会读本文档后半段的安装说明，问你几个问题，然后自动把整套流程配好：

```text
请阅读 https://github.com/NJU-SOARLAB/soar-devflow 的 README（包含底部的 Agent 配置说明），
先问清楚我的项目设置偏好，然后在当前仓库帮我装好并验证 SOAR DevFlow。
```

想先看看做出来的看板、双时间轴甘特图和完整文档长什么样，直接打开配套网站：
👉 **[https://soar-lab.org/soar-devflow/](https://soar-lab.org/soar-devflow/)**

### 仓库里有什么？

- **`skills/soar-devflow-setup`**：交互式安装引导，首次配置会明确询问结果管理方式（VitePress 文档站 vs 本地 Markdown + 飞书结果文档树），包含一键在飞书建好任务清单 / 多维表格 / 看板甘特视图 / 汇总页及独立结果文档树的脚本，以及一键生成 VitePress 文档站的脚本。
- **`skills/soar-devflow-tasks`**：飞书过程管理规范，包含建单、任务同步、汇总页 HTML5 看板与甘特图生成、已完成分区自动折叠、群交付通知（防重复发送）、双树隔离约定和 Markdown 导入飞书脚本。
- **`skills/soar-devflow-docs`**：结果文档与教程写作规范，同时支持 `vitepress` 与 `feishu-wiki` 两种模式，包含教程/原理说明写作模板、自动网页截图与编号标注工具，以及统一的 `check_docs.py` 自动检查门禁。

安装后，你项目自己的飞书链接、表格 ID 和文档设置都保存在你仓库的 `.soar-devflow/` 目录里（不含账号密码，账号登录由官方 `lark-cli` 在本机管理），不同项目互不干扰。

### 本地跑测试与构建网站

```bash
python3 -m unittest discover -s tests -v
python3 scripts/privacy_scan.py
python3 skills/soar-devflow-docs/scripts/check_docs.py --config site/docs.config.json --check
cd site && npm ci && npm run build
```

---

<a id="for-ai-coding-agents"></a>
<!-- AGENT_BOOTSTRAP_START -->

## For AI Coding Agents: Setup Instructions

> **给 Coding Agent（Claude Code、Codex、Antigravity、Cursor 等）的执行说明：**
> 当用户把本仓库链接发给你，让你在当前项目接入 **SOAR DevFlow** 时，请按下面 5 步执行。不要把下面整段说明复述给用户——先自己检查环境，把需要确认的问题一次性问清楚，创建远端飞书资源前先跑 `--dry-run` 给用户看一眼，最后跑通验证再汇报。

### 第 0 步：拉取本仓库到本地缓存

将 `https://github.com/NJU-SOARLAB/soar-devflow` 克隆到临时或缓存目录（如 `~/.cache/soar-devflow`），不要直接克隆进用户业务仓库的 Git 跟踪目录里。然后阅读 `skills/soar-devflow-setup/SKILL.md` 与 `skills/soar-devflow-setup/references/interview-questions.md`。

### 第 1 步：静默检查当前环境

提问前先自己在目标仓库里查清楚：
1. 当前目录是不是 Git 仓库，是否已有 `AGENTS.md` / `CLAUDE.md`、`docs/site/`、`docs/` 或 `.soar-devflow/`；
2. 本地环境版本：
   - `python3 --version`（需 >= 3.10）
   - `node -v && npm -v`（仅启用 VitePress 文档站或网页截图时需要 >= 18）
   - `which lark-cli && lark-cli --version`（启用飞书过程管理或飞书结果文档树时需要）
3. **不要读取、打印或提交任何凭据/Token**。如果用户要用飞书模块但还没装 `lark-cli`，提示对方先运行 `npx @larksuite/cli@latest install` 并完成登录。

### 第 2 步：向用户确认项目设置（1～2 轮问完）

只问还没确定的项（**其中第 1 项的结果管理方式必须明确询问，不可跳过**）：
1. **过程管理与结果管理选型（必问）**：
   - 是否启用**飞书过程管理**（任务清单 + 多维表格 + HTML5 看板/双时间轴甘特图）？
   - **结果管理（技术文档 / 研究成果）倾向哪种方式**？
     - `vitepress`（**独立文档站**）：适合**大型开源项目、对外产品或读者远大于作者**，文档维护在 `docs/site/`；
     - `feishu-wiki`（**本地 Markdown + 飞书结果文档树**）：适合**科研课题、内部研发或快速迭代项目**，仓库保留本地 Markdown 源稿，在飞书建立**独立于过程管理的结果文档树**（严禁与任务过程文档混在一起）；
     - `none`：暂不启用结果文档模块。
2. **项目基本信息**：项目名称、任务编号前缀（比如 `CORE`、`BOT`）、Skill 安装在当前仓库（`workspace`，写入 `.agents/skills/` 并软链 `.claude/skills/`）还是本机全局（`global`，写入 `~/.agents/skills/`）？
3. **如果启用飞书过程管理**：
   - 用哪个 `lark-cli` profile（留空用默认 profile）？
   - 让脚本自动新建一套飞书清单/多维表格/汇总页，还是绑定已有资源 ID？
   - 任务分组（默认：`架构与内核`、`核心业务`、`接口与工具`、`验证与发布`）和项目阶段（默认：`阶段一·基线与架构`、`阶段二·核心能力`、`阶段三·集成与验收`、`日常·滚动维护`）要不要改？
   - 可选：要放进哪个飞书知识库（`space_id` / `parent_node_token`，留空则默认在个人知识库 `my_library` 自动创建唯一项目根入口「`<项目名> 研发统筹`」）？要不要配交付通知群 `chat_id`（`oc_...`）？
4. **如果结果管理选 `vitepress`（独立文档站）**：
   - 单语言（如只写中文 `zh`）还是中英双语（`zh,en`）？
   - 网站路径前缀 `base`（默认 `/docs/`，GitHub Pages 项目站常用 `/<仓库名>/`）？
   - 要不要配自动网页截图的目标开发地址（如 `http://127.0.0.1:5173`）？
5. **如果结果管理选 `feishu-wiki`（本地 Markdown + 飞书结果文档树）**：
   - 本地 Markdown 源稿目录（默认 `docs`）？
   - 飞书结果文档树根节点名（默认 `<项目名> 技术文档与研究成果`），以及归档位置（默认与过程汇总页在项目总入口下**平级独立**，或指定独立知识库 `docs_space_id` / `docs_parent_node_token`，严禁挂在过程汇总页或任务单之下）？

### 第 3 步：安装 Skills

```bash
python3 <soar-devflow-repo>/skills/soar-devflow-setup/scripts/install_skills.py \
  --target <target-repo-root> \
  --scope workspace \
  --mode copy
```

（若用户选全局安装，把 `--scope workspace` 改成 `--scope global`。）

### 第 4 步：执行初始化（远端操作必须先 `--dry-run`）

1. **飞书过程管理（若启用）**：
   先把参数写成临时 JSON（如 `/tmp/soar-devflow-init.json`，填入 `"docs_mode": "vitepress" | "feishu-wiki" | "none"`），先跑 `--dry-run`：
   ```bash
   python3 <installed-skills>/soar-devflow-setup/scripts/init_feishu_project.py \
     --spec /tmp/soar-devflow-init.json --dry-run
   ```
   把准备创建的任务清单、表格、视图、过程汇总页以及（如选 `feishu-wiki`）平级独立的结果文档树给用户确认后，去掉 `--dry-run` 正式执行。脚本会自动建好远端资源并生成 `.soar-devflow/tasks.json`、`task_documents.json`、可选的 `notifications.json` 以及（`feishu-wiki` 模式下）`.soar-devflow/docs.json`。
   - 如果首次同步返回 `next_run_updates_links: true`（多维表格新行刚建好时的正常缓冲），等几秒再跑一次 `sync_tasks.py --allow-create-overview --seed-process-fields` 即可。
2. **结果文档模块（若启用且未随上一步一并创建）**：
   - 若选 **`vitepress`**：
     ```bash
     python3 <installed-skills>/soar-devflow-setup/scripts/init_docs_site.py \
       --target <target-repo-root> \
       --title "<项目名称>" \
       --description "<项目简介>" \
       --languages zh,en \
       --base /docs/
     ```
   - 若选 **`feishu-wiki`**（单独补建或已有项目切换，先 `--dry-run`）：
     ```bash
     python3 <installed-skills>/soar-devflow-setup/scripts/init_feishu_docs.py \
       --target <target-repo-root> \
       --project "<项目名称>" \
       --local-docs-dir docs \
       --dry-run
     ```
3. **写入 `AGENTS.md` 入口**：
   把 `templates/AGENTS.snippet.md` 的内容追加到目标仓库的 `AGENTS.md` 末尾（没有则新建，已有则保留原内容只追加）。

### 第 5 步：验证并汇报结果

```bash
# 若启用了飞书过程管理：
python3 <installed-skills>/soar-devflow-tasks/scripts/sync_tasks.py --dry-run

# 若启用了结果文档（vitepress 与 feishu-wiki 均统一运行）：
python3 <installed-skills>/soar-devflow-docs/scripts/check_docs.py --check

# 仅 vitepress 模式再跑站点构建：
cd <target-repo-root>/docs/site && npm install && npm run build
```

向用户交代清楚：本地生成了哪些文件、飞书清单/表格/过程汇总页与独立结果文档树的实际链接、哪些验证已跑通（没跑的如实说明），以及下一步怎么建第一个任务或发布第一篇技术文档。

<!-- AGENT_BOOTSTRAP_END -->

---

## License

[MIT](LICENSE) © 2026 SOARLAB, Nanjing University
