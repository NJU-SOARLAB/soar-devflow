---
translationKey: guide/docs-craft
sourceRevision: 3
---

# 结果文档与教程编写

很多项目让 AI 写文档，写出来一大堆正确的废话：想照着上手的人找不到第一步点哪里，想查原理的人找不到代码在哪个文件，或者为了内部科研项目硬搭一套文档站结果长期没人维护。`soar-devflow-docs` 支持两种结果文档形态（**独立 VitePress 文档站** vs **本地 Markdown + 飞书结果文档树**），并用同一套写作纪律与检查脚本兜底。

## 选好形态并把三类文档分开写 {#taxonomy}

首次配置时先按读者与作者比例选定结果管理形态（写入 `.soar-devflow/docs.json` 的 `mode` 字段），再把文档按读者目的分成三类：

- **`vitepress`（独立文档站）**：适合**大型开源项目、对外发布或读者远大于作者**的场景，全部技术文档集中放在 `docs/site/`，支持双语、全文检索与自动网页截图。
- **`feishu-wiki`（本地 Markdown + 飞书结果文档树）**：适合**科研课题、内部研发或快速迭代项目**，仓库保留本地 Markdown 源稿（如 `docs/`），在飞书知识库维护一棵**与过程管理树平级独立的结果文档树**，**严禁**把技术文档塞进任务单或把过程流水挂入结果树。

```mermaid
flowchart TD
  Choice["选择结果管理形态（.soar-devflow/docs.json）"]
  VP["mode: vitepress<br/>独立文档站 docs/site/<br/>适合大型开源 / 读者远大于作者"]
  FW["mode: feishu-wiki<br/>本地 docs/ + 独立飞书结果树<br/>适合科研与内部研发（与过程树隔离）"]
  Guide["guide/ 上手教程<br/>第一步第二步怎么操作？"]
  Ref["reference/ 原理与研究报告<br/>怎么设计的？实测指标与局限？"]
  Spec["spec/ 接口与参数规范<br/>数据格式、协议与约束是什么？"]

  Choice --> VP & FW
  VP & FW --> Guide & Ref & Spec
  Guide -.->|想懂背后逻辑：链向| Ref
  Ref -.->|想看怎么操作：链向| Guide
```

| 类别 | 给谁看 | 怎么写才好用 |
| --- | --- | --- |
| **上手教程 `guide/`** | 第一次用的人、操作员、新进组同学 | 按任务一步步编号写；每一步都写清楚输入什么、**正常应该看到什么结果**，配上标好序号的界面截图 |
| **原理说明与报告 `reference/`** | 要改代码、查 bug、审算法逻辑与实验数据的人 | 先说做什么和不做什么，再摆公式、流程图（Mermaid）或实测图表、参数表、具体源码文件路径，以及怎么自己跑测试验证 |
| **接口与参数规范 `spec/`** | 跨模块或跨团队对接的人 | 把字段类型、状态流转、报错约定写准确，给小标题加上固定 `{#id}` 锚点方便别处直接链接 |

## 现成的写作模板与核对习惯 {#templates}

在 `skills/soar-devflow-docs/references/` 里放好了两份直接能照着填的模板（无论 `vitepress` 还是 `feishu-wiki` 模式都适用）：

- **教程页 7 段结构**：一句话说明白本页干嘛 → 你将学会哪几件事 → 开始前准备什么 → 界面速览（带标号截图 + 标号对照表）→ 分步操作（带预期结果）→ 进阶用法 → 常见报错排查表 → 相关原理链接。
- **说明页 8 段结构**：设计目标与边界 → 模型与公式 → 数据流/状态机图 → 关键参数表（注明来自哪个配置文件）→ 核心代码路径列表 → 怎么复现验证 → 已知局限与容易误解的地方 → 核查发现（写文档时如果发现旧说法和当前代码不一致，直接如实写出来）。

写文档时要求 Agent 守住四条底线：
1. **对着当前源码写**：参数默认值、命令行开关、文件路径必须去代码里看一眼再写，不凭印象瞎编；
2. **做到哪说到哪**：还没做完或没测过的功能直接写明限制，不把“刚把接口接上”吹成“已经完整验证”；
3. **别把过程流水账搬进来**：哪天开会改了需求、拆了哪些任务记在飞书过程任务文档里，技术结果文档只写当前版本的设计、用法与实测结论；
4. **飞书双树绝不混放**（`feishu-wiki` 模式）：长期技术文档与研究报告统一归入结果树，更新时定点修改原节点以保留评论和固定 `/wiki/` 链接，不要把结果正文埋在过程任务单里。

## 自动网页截图与编号标注 {#screenshots}

在 `vitepress` 模式下（或有 Web UI 的项目里），手工截图最烦的是界面稍微改一点就得重截几十张图。`capture_shots.mjs` 支持把截图要求写进 JSON 配置文件，用 Playwright 自动打开浏览器截图并画上醒目的高亮框和 ①②③ 编号：

1. 在 `docs/site/shots/<页面>.json` 里写清楚要拍哪个路径、窗口多大、用深色还是浅色主题、要框出哪几个元素：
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
2. 跑一条命令生成或更新图片（输出到 `public/shots/<id>.png`）：
   ```bash
   node .agents/skills/soar-devflow-docs/scripts/capture_shots.mjs \
     --upstream http://127.0.0.1:5173 --only dashboard-overview
   ```
3. **不怕误触正在跑的服务**：配套的本地代理只转发页面读取请求，自动拦住所有 `POST/PUT/DELETE` 写请求，所以对着正在跑的开发环境截图也不会误点按钮改坏后台状态。如果弹窗在 `<dialog>` 顶层，标号框也会自动挂到弹窗上层不会被挡住。

## 提交前跑一遍自动检查（`check_docs.py`） {#gates}

光靠嘴上叮嘱很容易漏，提交或发版前跑一次 `check_docs.py --check`，脚本会根据 `.soar-devflow/docs.json` 的 `mode` 自动执行对应检查：

- **`vitepress` 模式检查项**：
  - **未闭合尖括号**：拦截正文里裸写的 `<stage>` 等会导致 Vue 模板构建失败的占位符；
  - **断链与缺图**：核查每个站内相对链接、锚点与 `public/` 图片真实存在；
  - **中英文对齐**（开启双语时）：核对 `sourceRevision` 与 `{#anchor}` 一一对应，禁止用 `@include` 偷懒；
  - **空壳水文与单源纪律**：拦截字数过少、缺配图页面以及站外随手堆放的重复技术 Markdown。
- **`feishu-wiki` 模式检查项**：
  - **过程树与结果树强隔离**：联合同仓 `.soar-devflow/tasks.json` 与 `task_documents.json`，强制确认结果树根节点与所有已登记结果文档既不是过程汇总页或任务单，也没有误挂到过程管理树之下；
  - **本地源稿与配图完整性**：确认登记在 `docs.json` 里的每篇本地 Markdown 源稿存在且非空、位于声明的 `local_docs_dirs` 内、无重复登记，且文内相对路径图片真实存在。

## 延伸阅读

- 查看 `.soar-devflow/docs.json` 两种模式的完整配置项：[配置文件说明](../reference/config-schema.md#docs-json)
- 了解飞书过程管理树与结果文档树的组织边界：[飞书过程管理](./task-workflow.md#truth-sources)
