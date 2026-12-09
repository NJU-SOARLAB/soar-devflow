---
translationKey: reference/cli-scripts
sourceRevision: 4
---

# 脚本与命令行说明

所有 Python 脚本都只依赖系统自带的 Python 3.10+ 标准库，不需要额外 `pip install`；输出结果统一是 JSON，方便人和 Agent 直接看结果。网页截图脚本使用 Node.js 运行，只在拍图时按需调用 Playwright。

```mermaid
flowchart LR
  Setup["安装与初始化<br/>install_skills · init_feishu_project · init_docs_site · init_feishu_docs"]
  Tasks["日常过程管理<br/>create_task · sync_tasks · render_overview · reconcile_sections · notify_delivery · export_feishu"]
  Docs["文档门禁与截图<br/>check_docs · capture_shots · readonly_preview"]
  Scan["开源前检查<br/>privacy_scan.py"]

  Setup --> Tasks & Docs
  Tasks & Docs --> Scan
```

## 安装与初始化脚本 {#setup-scripts}

- **`skills/soar-devflow-setup/scripts/install_skills.py`**
  把 3 个 Skill 装进目标仓库（`.agents/skills/` + `.claude/skills/` 软链）或本机全局目录（`~/.agents/skills/`）。
  - 常用参数：`--target PATH`、`--scope workspace|global`、`--mode copy|symlink`、`--relative`（工作区相对软链）、`--no-claude-link`
- **`skills/soar-devflow-setup/scripts/init_feishu_project.py`**
  一键在飞书建好任务清单、领域分组、多维表格、5 个看板/甘特视图、过程汇总页骨架和 `<前缀>-00` 小修滚动任务，并在本地写出 `.soar-devflow/` 配置文件。传入 `--docs-mode feishu-wiki` 时同步创建平级独立的结果文档树并写出 `.soar-devflow/docs.json`。
  - `--spec PATH`：从 JSON 文件读取初始化参数
  - `--docs-mode vitepress|feishu-wiki|none`：指定结果管理文档模式（`feishu-wiki` 时可配 `--docs-root-title`、`--docs-space-id`、`--docs-parent-node-token`、`--local-docs-dir`）
  - `--dry-run`：**只打印将要创建的资源清单，不往飞书写入任何东西**
  - `--skip-initial-sync`：建完后暂不执行第一次同步
- **`skills/soar-devflow-setup/scripts/init_docs_site.py`**
  在目标仓库生成配好搜索、流程图、公式和图片放大的 VitePress 文档站骨架与 `mode: "vitepress"` 的 `.soar-devflow/docs.json`（适合大型开源项目，读者远大于作者）。
  - 常用参数：`--target PATH`、`--title TEXT`、`--languages zh|zh,en`、`--base /docs/`、`--site-dir docs/site`
- **`skills/soar-devflow-setup/scripts/init_feishu_docs.py`**
  为已有项目或仅需飞书结果文档树的仓库单独创建**与过程管理树严格隔离的飞书结果文档树根节点**，并写出 `mode: "feishu-wiki"` 的 `.soar-devflow/docs.json`。自动读取同仓 `tasks.json` 校验父节点绝不落入过程汇总页或任何任务单之下。
  - 常用参数：`--target PATH`、`--project TEXT`、`--title TEXT`、`--space-id ID`、`--parent-node-token TOK`、`--local-docs-dir docs`、`--link-tasks-config`、`--dry-run`

## 过程管理脚本 {#task-scripts}

- **`skills/soar-devflow-tasks/scripts/create_task.py`**
  一键建单：检查远端任务去重并自动分配下一个 `<前缀>-NN` 编号，创建唯一任务文档并先移入过程管理树（主任务挂在过程汇总页下，子任务挂在父任务下，绝不误挂入结果树）拿到最终 Wiki 链接，再创建原生任务、挂载汇总页并原子更新 `task_documents.json`。
  - 常用参数：`--config PATH`、`--title TEXT`、`--section NAME`、`--id ID`、`--parent-guid GUID`、`--start/--due YYYY-MM-DD`、`--user-quote TEXT`、`--dry-run`
- **`skills/soar-devflow-tasks/scripts/sync_tasks.py`**
  把飞书原生任务同步到多维表格（自动兼容 `[ID]`、`ID：`、`ID ` 等前缀并按 `task_documents.json`/任务描述补齐空文档链接），同时更新过程汇总页顶部的 HTML5 看板/甘特图和下方的待办/已完成分区，并强制校验过程汇总页与结果树根节点不重合。按 `tasklist_guid` 加文件锁，多 worktree 并发跑也不会产生重复行。
  - `--config PATH`：指定配置文件（不传则自动往上找 `.soar-devflow/tasks.json`）
  - `--dry-run`：只读远端数据并算差异，不改表格和文档
  - `--allow-create-overview`：汇总页里还没有看板块时允许首次插入
  - `--seed-process-fields`：仅对表格里还空着的字段填入初始预设值，不覆盖手改内容
  - `--reconcile-wiki-tree`：审计并一键归位历史任务的 Wiki 父子节点层级
- **`skills/soar-devflow-tasks/scripts/render_overview.py`**
  平时由 `sync_tasks.py` 自动调用；也可以单独拿来把一份 JSON 数据渲染成独立网页：
  - `--data fixture.json --output overview.html`
- **`skills/soar-devflow-tasks/scripts/reconcile_sections.py`**
  由 `sync_tasks.py` 自动调用，按飞书原生任务是否完成，把汇总页里的任务块和相邻文档链接移到「待办」或「已完成」下，改动前自动留本地备份并在改完后重读核对。
- **`skills/soar-devflow-tasks/scripts/notify_delivery.py`**
  做完一项交付后往飞书群发通知；必须传 `--delivery`，不会在后台自己扫描。
  - 常用参数：`--config PATH`、`--delivery FILE|-`、`--dry-run`
- **`skills/soar-devflow-tasks/scripts/export_feishu.py`**
  把 Markdown 转成飞书文档 XML（里面的 Mermaid 代码块会自动变成飞书原生画板）：
  - `python3 export_feishu.py source.md --output out.xml`

## 结果文档与自动截图脚本 {#docs-scripts}

- **`skills/soar-devflow-docs/scripts/check_docs.py`**
  统一文档检查门禁，按 `.soar-devflow/docs.json` 的 `mode` 自动分流：`vitepress` 模式查断链、缺图、未闭合尖括号、中英文锚点一致与字数；`feishu-wiki` 模式校验结果文档树与过程管理树严格隔离，以及已登记本地 Markdown 源稿与相对配图的完整性：
  - `--config PATH`、`--check`（只检查不跑构建）、`--build`（仅 `vitepress` 模式检查通过后顺便执行 `npm run build`）
- **`skills/soar-devflow-docs/scripts/capture_shots.mjs`**
  按 `shots/*.json` 配置自动打开浏览器截图并画上编号框：
  - `--config PATH`、`--upstream URL`、`--only id1,id2`、`--list`、`--hook ./custom-hook.mjs`
- **`skills/soar-devflow-docs/scripts/readonly_preview.mjs`**
  供 `capture_shots.mjs` 调用的本地只读代理，自动拦截非 `GET`/`HEAD` 写请求，保护正在运行的服务。

## 隐私检查脚本 {#privacy-scan}

- **`scripts/privacy_scan.py`**
  在公开仓库或发版前扫一遍全库文本文件，检查有没有误留内网 Tailscale 地址、本机个人目录路径、具体飞书租户链接、群号/用户 ID 或密钥 Token。
  - 常用参数：`--root PATH`、`--include-untracked`、`--allow GLOB`、`--json`

## 相关指南

- 日常任务同步与验收流程见 [飞书过程管理](../guide/task-workflow.md#daily-loop)，结果文档选型、写作与门禁见 [结果文档与教程编写](../guide/docs-craft.md#gates)。
