"""Unit tests for init_feishu_project.py bootstrapper."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/soar-devflow-setup/scripts"))
import init_feishu_project as init_mod


class InitFeishuProjectTests(unittest.TestCase):
    def test_plan_summary_includes_all_resources(self):
        spec = {
            "project": "Atlas Sim",
            "task_prefix": "ATL",
            "profile": "team",
            "sections": ["内核", "接口"],
            "stages": ["阶段一", "日常"],
            "timezone": "Asia/Shanghai",
            "timezone_offset_hours": 8,
            "output_dir": ".soar-devflow",
            "chat_id": "oc_example_chat",
        }
        plan = init_mod.plan_summary(spec)
        self.assertTrue(plan["dry_run"])
        self.assertEqual(plan["planned_remote_resources"]["minor_fix_task"], "[ATL-00] 小修小补与日常维护滚动记录")
        self.assertGreaterEqual(plan["planned_remote_resources"]["field_count"], 20)
        self.assertIn(".soar-devflow/notifications.json", plan["planned_local_files"])

    def test_mocked_bootstrap_creates_configs_and_views(self):
        calls = []
        created_task_payloads = []
        updated_doc_contents = []
        view_counter = [0]
        doc_counter = [0]

        def fake_cli(profile, args, cwd=None):
            calls.append((profile, args[:2]))
            cmd = tuple(args[:2])
            if cmd == ("task", "+tasklist-create"):
                return {"tasklist": {"guid": "tl-1", "url": "https://applink.feishu.cn/client/todo/task_list?guid=tl-1"}}
            if cmd == ("task", "sections"):
                name = json.loads(args[args.index("--data") + 1])["name"]
                return {"section": {"guid": f"sec-{name}"}}
            if cmd == ("base", "+base-create"):
                return {"base_token": "b-1", "table_id": "tbl-1", "url": "https://example.feishu.cn/base/b-1"}
            if cmd == ("base", "+field-create"):
                fields = json.loads(args[args.index("--json") + 1])
                self.assertEqual([f["name"] for f in fields], ["前置任务", "父任务"])
                self.assertTrue(all(f["link_table"] == "tbl-1" for f in fields))
                return {"created": 2}
            if cmd == ("base", "+view-create"):
                view_counter[0] += 1
                return {"view_id": f"vew-{view_counter[0]}"}
            if cmd in (("base", "+view-set-group"), ("base", "+view-set-timebar")):
                return {"ok": True}
            if cmd == ("docs", "+create"):
                doc_counter[0] += 1
                return {"document": {"document_id": f"doc-{doc_counter[0]}", "url": f"https://example.feishu.cn/docx/doc-{doc_counter[0]}"}}
            if cmd == ("docs", "+fetch"):
                return {"document": {"content": '<h1 id="h1a">待办</h1><h2 id="h2a">内核</h2><h2 id="h2b">工程</h2><h1 id="h1d">已完成</h1><h2 id="h2c">内核</h2><h2 id="h2d">工程</h2>'}}
            if cmd == ("docs", "+update"):
                updated_doc_contents.append(args[args.index("--content") + 1])
                return {"result": "success"}
            if cmd == ("task", "tasks"):
                created_task_payloads.append(json.loads(args[args.index("--data") + 1]))
                return {"task": {"guid": "minor-guid", "url": "https://applink.feishu.cn/client/todo/detail?guid=minor-guid"}}
            if cmd == ("wiki", "+move"):
                tok = args[args.index("--obj-token") + 1]
                return {"node_token": f"node-{tok}", "url": f"https://example.feishu.cn/wiki/node-{tok}"}
            raise AssertionError(f"Unexpected command: {args}")

        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "project": "Atlas Sim",
                "task_prefix": "ATL",
                "profile": "team",
                "space_id": "70001",
                "parent_node_token": "root-node",
                "chat_id": "oc_example_chat",
                "sections": ["内核", "工程"],
                "stages": ["阶段一", "日常"],
                "timezone": "Asia/Shanghai",
                "timezone_offset_hours": 8,
                "output_dir": str(Path(tmp) / ".soar-devflow"),
            }
            sync_calls = []

            def two_pass_sync(cfg):
                sync_calls.append(cfg["document_id"])
                if len(sync_calls) == 1:
                    return {"tasks": 1, "new_rows": 1, "next_run_updates_links": True}
                return {"tasks": 1, "updated_rows": 1, "visualization": {"status": "updated"}}

            res = init_mod.bootstrap(spec, cli_fn=fake_cli, sync_fn=two_pass_sync, retry_delay=0)
            self.assertEqual(res["tasklist_guid"], "tl-1")
            self.assertEqual(len(sync_calls), 2)
            self.assertEqual(res["sync_result"]["visualization"]["status"], "updated")
            tasks_cfg = json.loads(Path(res["tasks_config"]).read_text(encoding="utf-8"))
            self.assertEqual(tasks_cfg["minor_fixes_task_id"], "ATL-00")
            self.assertEqual(tasks_cfg["document_node_token"], "node-doc-2")
            self.assertEqual(tasks_cfg["base_node_token"], "node-b-1")
            self.assertEqual(tasks_cfg["base_wiki_url"], "https://example.feishu.cn/wiki/node-b-1")
            self.assertEqual(tasks_cfg["document_visualization"]["marker"], "atlas-sim-overview-v1")
            # Verify minor_task description & overwritten overview doc include bookmark, Base views, and /wiki/ URLs
            self.assertIn("https://example.feishu.cn/wiki/node-doc-1", created_task_payloads[0]["description"])
            self.assertTrue(updated_doc_contents)
            ov_xml = updated_doc_contents[0]
            self.assertIn('<bookmark name="Atlas Sim · 研发任务 TODO（按领域分组）"', ov_xml)
            self.assertIn("https://applink.feishu.cn/client/todo/task_list?guid=tl-1", ov_xml)
            self.assertIn("按阶段查看", ov_xml)
            self.assertIn("甘特排期", ov_xml)
            self.assertIn("AI 甘特", ov_xml)
            self.assertIn("优先级看板", ov_xml)
            self.assertIn("https://example.feishu.cn/wiki/node-b-1", ov_xml)
            self.assertIn("https://example.feishu.cn/wiki/node-doc-1", ov_xml)
            notify_cfg = json.loads(Path(res["notifications_config"]).read_text(encoding="utf-8"))
            self.assertEqual(notify_cfg["mode"], "agent")
            self.assertEqual(notify_cfg["chat_id"], "oc_example_chat")

    def test_bootstrap_defaults_to_my_library_with_root_hub_and_nested_tables_id(self):
        wiki_moves = []
        updated_docs = {}
        view_counter = [0]
        doc_counter = [0]

        def fake_cli(profile, args, cwd=None):
            cmd = tuple(args[:2])
            if cmd == ("task", "+tasklist-create"):
                return {"tasklist": {"guid": "tl-2", "url": "https://applink.feishu.cn/client/todo/task_list?guid=tl-2"}}
            if cmd == ("task", "sections"):
                name = json.loads(args[args.index("--data") + 1])["name"]
                return {"section": {"guid": f"sec-{name}"}}
            if cmd == ("base", "+base-create"):
                # Match lark-cli 1.0.100 nested tables[0].id format
                return {"base_token": "b-2", "tables": [{"id": "tbl-nested"}], "url": "https://example.feishu.cn/base/b-2"}
            if cmd == ("base", "+field-create"):
                fields = json.loads(args[args.index("--json") + 1])
                self.assertTrue(all(f["link_table"] == "tbl-nested" for f in fields))
                return {"created": 2}
            if cmd == ("base", "+view-create"):
                view_counter[0] += 1
                return {"view_id": f"vew-{view_counter[0]}"}
            if cmd in (("base", "+view-set-group"), ("base", "+view-set-timebar")):
                return {"ok": True}
            if cmd == ("wiki", "spaces"):
                return {"space": {"space_id": "7479103960788287489", "space_type": "my_library"}}
            if cmd == ("wiki", "+node-create"):
                return {"node_token": "node-hub", "obj_token": "doc-hub", "url": "https://example.feishu.cn/wiki/node-hub"}
            if cmd == ("docs", "+create"):
                doc_counter[0] += 1
                return {"document": {"document_id": f"doc-{doc_counter[0]}", "url": f"https://example.feishu.cn/docx/doc-{doc_counter[0]}"}}
            if cmd == ("wiki", "+move"):
                tok = args[args.index("--obj-token") + 1]
                parent = args[args.index("--target-parent-token") + 1]
                wiki_moves.append((args[args.index("--obj-type") + 1], tok, parent))
                return {"node_token": f"node-{tok}", "url": f"https://example.feishu.cn/wiki/node-{tok}"}
            if cmd == ("task", "tasks"):
                return {"task": {"guid": "minor-guid-2", "url": "https://applink.feishu.cn/client/todo/detail?guid=minor-guid-2"}}
            if cmd == ("docs", "+update"):
                doc_id = args[args.index("--doc") + 1]
                updated_docs[doc_id] = args[args.index("--content") + 1]
                return {"result": "success"}
            raise AssertionError(f"Unexpected command: {args}")

        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "project": "SpatialVBox",
                "task_prefix": "PSW",
                "profile": "soarlab",
                "sections": ["架构", "发布"],
                "stages": ["阶段0", "日常"],
                "timezone": "Asia/Shanghai",
                "timezone_offset_hours": 8,
                "output_dir": str(Path(tmp) / ".soar-devflow"),
            }
            res = init_mod.bootstrap(spec, cli_fn=fake_cli, sync_fn=lambda cfg: {"synced": True})
            tasks_cfg = json.loads(Path(res["tasks_config"]).read_text(encoding="utf-8"))
            self.assertEqual(tasks_cfg["space_id"], "7479103960788287489")
            self.assertEqual(tasks_cfg["hub_node_token"], "node-hub")
            self.assertEqual(tasks_cfg["parent_node_token"], "node-hub")
            self.assertEqual(tasks_cfg["table_id"], "tbl-nested")
            self.assertEqual(tasks_cfg["base_node_token"], "node-b-2")
            # Overview nests under hub; Base and minor-fix nest under overview
            self.assertEqual(wiki_moves, [
                ("docx", "doc-2", "node-hub"),
                ("bitable", "b-2", "node-doc-2"),
                ("docx", "doc-1", "node-doc-2"),
            ])
            # Overview doc contains bookmark card, view quick-links, and single-source note
            ov_xml = updated_docs["doc-2"]
            self.assertIn("<bookmark ", ov_xml)
            self.assertIn("按阶段查看", ov_xml)
            self.assertIn("https://example.feishu.cn/wiki/node-b-2", ov_xml)
            self.assertIn("https://example.feishu.cn/wiki/node-doc-1", ov_xml)
            # Hub doc links overview, base, and tasklist
            hub_xml = updated_docs["doc-hub"]
            self.assertIn("https://example.feishu.cn/wiki/node-doc-2", hub_xml)
            self.assertIn("https://example.feishu.cn/wiki/node-b-2", hub_xml)

    def test_bootstrap_feishu_wiki_docs_mode_creates_isolated_sibling_results_tree(self):
        created_wiki_nodes = []
        updated_docs = {}
        view_counter = [0]
        doc_counter = [0]

        def fake_cli(profile, args, cwd=None):
            cmd = tuple(args[:2])
            if cmd == ("task", "+tasklist-create"):
                return {"tasklist": {"guid": "tl-3", "url": "https://applink.feishu.cn/client/todo/task_list?guid=tl-3"}}
            if cmd == ("task", "sections"):
                name = json.loads(args[args.index("--data") + 1])["name"]
                return {"section": {"guid": f"sec-{name}"}}
            if cmd == ("base", "+base-create"):
                return {"base_token": "b-3", "tables": [{"id": "tbl-3"}], "url": "https://example.feishu.cn/base/b-3"}
            if cmd == ("base", "+field-create"):
                return {"created": 2}
            if cmd == ("base", "+view-create"):
                view_counter[0] += 1
                return {"view_id": f"vew-{view_counter[0]}"}
            if cmd in (("base", "+view-set-group"), ("base", "+view-set-timebar")):
                return {"ok": True}
            if cmd == ("wiki", "spaces"):
                return {"space": {"space_id": "70009", "space_type": "my_library"}}
            if cmd == ("wiki", "+node-create"):
                title = args[args.index("--title") + 1]
                parent = args[args.index("--parent-node-token") + 1] if "--parent-node-token" in args else ""
                idx = len(created_wiki_nodes) + 1
                created_wiki_nodes.append((title, parent))
                tok = "node-hub" if idx == 1 else "node-results"
                obj = "doc-hub" if idx == 1 else "doc-results"
                return {"node_token": tok, "obj_token": obj, "url": f"https://example.feishu.cn/wiki/{tok}"}
            if cmd == ("docs", "+create"):
                doc_counter[0] += 1
                return {"document": {"document_id": f"doc-{doc_counter[0]}", "url": f"https://example.feishu.cn/docx/doc-{doc_counter[0]}"}}
            if cmd == ("wiki", "+move"):
                tok = args[args.index("--obj-token") + 1]
                return {"node_token": f"node-{tok}", "url": f"https://example.feishu.cn/wiki/node-{tok}"}
            if cmd == ("task", "tasks"):
                return {"task": {"guid": "minor-guid-3", "url": "https://applink.feishu.cn/client/todo/detail?guid=minor-guid-3"}}
            if cmd == ("docs", "+update"):
                updated_docs[args[args.index("--doc") + 1]] = args[args.index("--content") + 1]
                return {"result": "success"}
            raise AssertionError(f"Unexpected command: {args}")

        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "project": "SLAM Lab",
                "task_prefix": "SL",
                "profile": "team",
                "docs_mode": "feishu-wiki",
                "local_docs_dirs": ["docs"],
                "sections": ["前端", "后端"],
                "stages": ["阶段一", "日常"],
                "timezone": "Asia/Shanghai",
                "timezone_offset_hours": 8,
                "output_dir": str(Path(tmp) / ".soar-devflow"),
            }
            plan = init_mod.plan_summary(spec)
            self.assertEqual(plan["docs_mode"], "feishu-wiki")
            self.assertIn("results_doc_tree", plan["planned_remote_resources"])
            self.assertTrue(plan["planned_remote_resources"]["results_doc_tree"]["isolated_from_process_overview"])
            self.assertIn(f"{spec['output_dir']}/docs.json", plan["planned_local_files"])

            res = init_mod.bootstrap(spec, cli_fn=fake_cli, sync_fn=lambda cfg: {"synced": True})
            self.assertEqual(res["docs_mode"], "feishu-wiki")
            self.assertEqual(res["results_node_token"], "node-results")
            # Hub is created at root; results tree is created under hub (sibling of overview, NOT inside overview!)
            self.assertEqual(created_wiki_nodes, [
                ("SLAM Lab 研发统筹", ""),
                ("SLAM Lab 技术文档与研究成果", "node-hub"),
            ])
            tasks_cfg = json.loads(Path(res["tasks_config"]).read_text(encoding="utf-8"))
            self.assertEqual(tasks_cfg["docs_mode"], "feishu-wiki")
            self.assertEqual(tasks_cfg["results_node_token"], "node-results")
            self.assertNotEqual(tasks_cfg["results_node_token"], tasks_cfg["document_node_token"])

            docs_cfg = json.loads(Path(res["docs_config"]).read_text(encoding="utf-8"))
            self.assertEqual(docs_cfg["mode"], "feishu-wiki")
            self.assertEqual(docs_cfg["feishu_wiki"]["root_node_token"], "node-results")
            self.assertEqual(docs_cfg["feishu_wiki"]["process_overview_node_token"], "node-doc-2")
            self.assertIn("node-doc-2", docs_cfg["separation"]["disallowed_parent_tokens"])

            # Hub and overview both explicitly cross-link the separate result tree without mentioning docs/site/
            self.assertIn("https://example.feishu.cn/wiki/node-results", updated_docs["doc-hub"])
            self.assertIn("https://example.feishu.cn/wiki/node-results", updated_docs["doc-2"])
            self.assertNotIn("docs/site/", updated_docs["doc-2"])

    def test_bootstrap_feishu_wiki_rejects_docs_parent_equal_to_process_overview(self):
        view_counter = [0]
        doc_counter = [0]

        def fake_cli(profile, args, cwd=None):
            cmd = tuple(args[:2])
            if cmd == ("task", "+tasklist-create"):
                return {"tasklist": {"guid": "tl-4", "url": "https://applink.feishu.cn/client/todo/task_list?guid=tl-4"}}
            if cmd == ("task", "sections"):
                name = json.loads(args[args.index("--data") + 1])["name"]
                return {"section": {"guid": f"sec-{name}"}}
            if cmd == ("base", "+base-create"):
                return {"base_token": "b-4", "tables": [{"id": "tbl-4"}], "url": "https://example.feishu.cn/base/b-4"}
            if cmd == ("base", "+field-create"):
                return {"created": 2}
            if cmd == ("base", "+view-create"):
                view_counter[0] += 1
                return {"view_id": f"vew-{view_counter[0]}"}
            if cmd in (("base", "+view-set-group"), ("base", "+view-set-timebar")):
                return {"ok": True}
            if cmd == ("docs", "+create"):
                doc_counter[0] += 1
                return {"document": {"document_id": f"doc-{doc_counter[0]}", "url": f"https://example.feishu.cn/docx/doc-{doc_counter[0]}"}}
            if cmd == ("wiki", "+move"):
                tok = args[args.index("--obj-token") + 1]
                return {"node_token": f"node-{tok}", "url": f"https://example.feishu.cn/wiki/node-{tok}"}
            if cmd == ("task", "tasks"):
                return {"task": {"guid": "minor-guid-4", "url": "https://applink.feishu.cn/client/todo/detail?guid=minor-guid-4"}}
            raise AssertionError(f"Unexpected command: {args}")

        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "project": "Bad Nest",
                "task_prefix": "BN",
                "space_id": "70001",
                "parent_node_token": "root-node",
                "docs_mode": "feishu-wiki",
                "docs_parent_node_token": "node-doc-2",  # collides with overview node
                "sections": ["核心"],
                "stages": ["阶段一"],
                "timezone": "Asia/Shanghai",
                "timezone_offset_hours": 8,
                "output_dir": str(Path(tmp) / ".soar-devflow"),
            }
            with self.assertRaisesRegex(ValueError, "Refusing to mix result docs into process management"):
                init_mod.bootstrap(spec, cli_fn=fake_cli)


if __name__ == "__main__":
    unittest.main()
