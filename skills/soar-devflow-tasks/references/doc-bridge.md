# 飞书过程管理与文档站的同源桥接

写一份源稿，按读者和用途呈现，消灭两份正文不同步的长期腐烂。

## 三类内容的分工

1. **过程与讨论 → 协同平台（飞书/Lark）**
   每任务唯一主文档集中需求、原话、进度、反馈、版本与验收。日常小修记入滚动小修文档，不零碎建单。
2. **完整技术阅读 → 仓库在线文档站（VitePress）**
   教程（`guide/`）、原理与设计说明（`reference/`）、接口与协议规范（`spec/`）只以仓库 `docs/site/` 为唯一维护源（见技能 `soar-devflow-docs`）。任务编号和过程流水不塞进技术正文；任务主文档链接到对应技术页面或锚点。
3. **精选技术资料 → 同源导入飞书在线文档**
   架构方案、关键算法、核心协议或团队评审必读文档，应允许在飞书直接阅读而不只给外链——但**必须由仓库同一 Markdown 源稿导出/导入**，禁止让 Agent 再手写第二份同义稿。

## Markdown 同源导入飞书

1. **默认路径（整份导入 docx）**：
   ```bash
   lark-cli drive +import --file ./docs/site/reference/architecture.md --type docx --name "系统架构设计" --as user --profile <profile>
   ```
   如需归档到知识库，再执行 `lark-cli wiki +move --obj-type docx --obj-token <token> --target-space-id <space_id> --target-parent-token <parent_node>`。
2. **含 Mermaid 图表需要原生白板时**：
   使用配套脚本将纯净 Markdown 子集转为 Lark DocxXML（Mermaid 代码块自动转为 `<whiteboard type="mermaid">`）：
   ```bash
   python3 <skills_dir>/soar-devflow-tasks/scripts/export_feishu.py ./source.md --output /tmp/doc.xml
   lark-cli docs +create --doc-format xml --content @/tmp/doc.xml --as user --profile <profile>
   ```
3. **更新已有精选文档**：
   导入命令会创建新文档；更新既有在线文档时应复用原资源、定点合并差异，保护远端人工修改与评论区，不重复创建同名副本。在文档顶部注明仓库源路径、源提交哈希与在线文档站入口。

## 飞书知识库树形归档规范（防文档散落）

严禁把汇总页、多维表格、架构文档与任务主文档平铺散落在个人云盘根目录。项目的所有飞书在线文档必须统一收敛到知识库（默认个人知识库 `my_library` 或团队指定 `space_id`）下的**同一棵项目文档树**：

```text
📄 <项目名> 研发统筹（项目总入口父节点：parent_node_token / hub_node_token）
├── 📐 <项目名> 系统架构与设计（从 docs/site/ 单源导出的精选技术文档，可并列挂载多篇）
└── 📊 <项目名> 任务汇总与推进总览（document_node_token，含顶部书签卡 + HTML5 看板/甘特 + 快捷视图栏 + 原生任务块）
    ├── 📋 <项目名> 研发推进表（Base 多维表格，base_node_token）
    ├── [<PREFIX>-00] 小修小补与日常维护滚动记录
    └── [<PREFIX>-01] ~ [<PREFIX>-NN] 主任务唯一文档
        └── [<PREFIX>-01A] ~ [<PREFIX>-01Z] 对应子任务唯一文档（挂在父任务文档节点下）
```

- **汇总页标准头部结构**：顶部放置指向原生任务清单的 `<bookmark>` 卡片 → 紧随唯一一块 HTML5 互动总览（`render_overview.py` 优先锚定 `<bookmark>` 下方插入） → 快捷导航行（`按阶段查看 · 甘特排期 · AI 甘特 · 验收看板 · 优先级看板 · 推进仪表盘 · 小修小补记录`） → 技术资料单源阅读说明 → 待办/已完成自动折叠说明 → `待办` / `已完成` 分区。
- **自动归位**：`.soar-devflow/tasks.json` 写齐 `space_id`、`parent_node_token` 与 `document_node_token` 后，`create_task.py` 每次新建主任务都会先通过 `wiki +move` 把任务主文档挂到「任务汇总与推进总览」子节点下，新建子任务（`--parent-guid`）则自动把子任务文档挂到对应父任务文档的 Wiki 节点下，再把最终 `/wiki/...` 链接写入原生任务与汇总页。
- **存量散落文档整理**：若既有项目文档曾建在个人云盘根目录，先解析目标知识库 `space_id`（个人库查 `wiki spaces get --params '{"space_id":"my_library"}'`），创建 `<项目名> 研发统筹` 根节点，再用 `lark-cli wiki +move` 把架构文档、汇总页移到根节点下，把多维表格与主任务文档移到汇总页子节点下、子任务文档移到父任务文档下（或直接执行 `sync_tasks.py --reconcile-wiki-tree --dry-run` 审计并一键归位任务树），最后把 `space_id` / `parent_node_token` / `hub_*` / `document_node_token` / `node_token` 回写 `.soar-devflow/tasks.json` 与 `task_documents.json`。
