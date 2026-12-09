"""Safety and state-transition checks for sync_tasks.py."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/soar-devflow-tasks/scripts"))
import sync_tasks as sync


class SyncTasksTests(unittest.TestCase):
    def task(self, **changes):
        return {
            "guid": "one",
            "summary": "[PRJ-01] Task one",
            "url": "https://applink.feishu.cn/client/todo/detail?guid=one",
            "members": [],
            "completed_at": "0",
            **changes,
        }

    def test_completion_and_reopen_follow_native_task(self):
        done = sync.mirror_fields(self.task(completed_at="123"), {}, {"one": "rec1"}, "2026-11-22T01:00:00+08:00")
        self.assertEqual(done["执行状态"], ["已完成"])
        self.assertTrue(done["任务已完成"])
        reopened = sync.mirror_fields(self.task(), {"执行状态": ["已完成"]}, {"one": "rec1"}, "2026-11-22T01:00:00+08:00")
        self.assertEqual(reopened["执行状态"], ["未开始"])
        self.assertFalse(reopened["任务已完成"])

    def test_unfinished_task_preserves_manual_review_state(self):
        fields = sync.mirror_fields(self.task(), {"执行状态": ["待人工验收"]}, {"one": "rec1"}, "2026-11-22T01:00:00+08:00")
        self.assertNotIn("执行状态", fields)
        self.assertNotIn("证据链接", fields)
        self.assertFalse(fields["任务已完成"])

    def test_dependencies_and_parent_use_record_ids(self):
        task = self.task(
            dependencies=[{"type": "prev", "task_guid": "two"}, {"type": "next", "task_guid": "three"}],
            parent_task_guid="two",
        )
        fields = sync.mirror_fields(task, {}, {"one": "rec1", "two": "rec2"}, "2026-11-22T01:00:00+08:00")
        self.assertEqual(fields["前置任务"], [{"id": "rec2"}])
        self.assertEqual(fields["父任务"], [{"id": "rec2"}])
        self.assertEqual(fields["层级"], ["子任务"])

    def test_unknown_dependency_and_duplicate_guid_fail_closed(self):
        with self.assertRaises(RuntimeError):
            sync.mirror_fields(self.task(dependencies=[{"type": "prev", "task_guid": "missing"}]), {}, {}, "now")
        with self.assertRaises(RuntimeError):
            sync.index_rows([{"Task GUID": "same"}, {"Task GUID": "same"}])

    def test_multiple_assignees_fail_closed_unless_configured(self):
        task = self.task(members=[{"id": n, "role": "assignee", "type": "user"} for n in ["a", "b"]])
        with self.assertRaises(RuntimeError):
            sync.mirror_fields(task, {}, {"one": "rec1"}, "now")
        ok = sync.mirror_fields(task, {}, {"one": "rec1"}, "now", config={"allow_multiple_assignees": True})
        self.assertEqual(len(ok["负责人"]), 2)

    def test_pagination_and_stalled_page_detection(self):
        pages = [
            {"items": [{"guid": "a"}], "has_more": True, "page_token": "next"},
            {"items": [{"guid": "b"}], "has_more": False},
        ]
        with patch.object(sync, "cli", side_effect=pages):
            self.assertEqual(len(sync.paged_tasks({}, "tasklists", {"tasklist_guid": "list"})), 2)
        with patch.object(sync, "cli", return_value=pages[0]):
            with self.assertRaises(RuntimeError):
                sync.paged_tasks({}, "tasklists", {})

    def test_dry_run_never_writes_and_keeps_orphans(self):
        with patch.object(sync, "read_tasks", return_value={"one": self.task()}), \
             patch.object(sync, "read_rows", return_value=[{"Task GUID": "one", "record_id": "rec1"},
                                                           {"Task GUID": "old", "record_id": "rec2"}]), \
             patch.object(sync, "cli") as cli:
            report = sync.sync({}, dry_run=True)
            cli.assert_not_called()
            self.assertEqual(report["orphaned_rows_preserved"], ["old"])

    def test_category_and_subtask_inheritance(self):
        parent = self.task(guid="parent", tasklists=[{"tasklist_guid": "project", "section_guid": "s1"}])
        child = self.task(parent_task_guid="parent")
        tasks = {"parent": parent, "one": child}
        sections = {"s1": "算法", "s2": "交互"}
        self.assertEqual(sync.task_category(child, tasks, "project", sections), "算法")
        child["tasklists"] = [{"tasklist_guid": "project", "section_guid": "s2"}]
        self.assertEqual(sync.task_category(child, tasks, "project", sections), "交互")

    def test_seed_process_fields_backfills_only_empty_fields(self):
        seed = {"one": {"stage": "阶段一", "priority": "P0·架构前置", "ai_hours": 1.5, "start": "2026-11-22", "due": "2026-11-23"}}
        fields = sync.mirror_fields(
            self.task(),
            {"阶段": ["已有阶段"]},
            {"one": "rec1"},
            "2026-11-22T10:00:00+08:00",
            seed_by_guid=seed,
        )
        self.assertNotIn("阶段", fields)
        self.assertEqual(fields["优先级"], ["P0·架构前置"])
        self.assertEqual(fields["AI开发估算小时"], 1.5)
        self.assertEqual(fields["AI计划开始"], "2026-11-22T09:00:00+08:00")

    def test_parse_task_id_and_title_handles_bracket_and_plain_prefixes(self):
        self.assertEqual(sync.parse_task_id_and_title("[PRJ-14] Bracketed"), ("PRJ-14", "Bracketed"))
        self.assertEqual(sync.parse_task_id_and_title("PRJ-52：Fullwidth colon"), ("PRJ-52", "Fullwidth colon"))
        self.assertEqual(sync.parse_task_id_and_title("PRJ-39: ASCII colon"), ("PRJ-39", "ASCII colon"))
        self.assertEqual(sync.parse_task_id_and_title("PRJ-50 Space separated"), ("PRJ-50", "Space separated"))
        self.assertEqual(sync.parse_task_id_and_title("PRJ-05A - Subtask title"), ("PRJ-05A", "Subtask title"))
        self.assertEqual(sync.parse_task_id_and_title("Unnumbered task"), ("", "Unnumbered task"))

    def test_doc_url_backfilled_from_task_documents_or_description_without_overwriting(self):
        task = self.task(description="详情见任务文档：https://example.feishu.cn/wiki/fromDesc")
        fields_desc = sync.mirror_fields(task, {}, {"one": "rec1"}, "2026-11-22T10:00:00+08:00")
        self.assertEqual(fields_desc["飞书文档"], "https://example.feishu.cn/wiki/fromDesc")
        fields_map = sync.mirror_fields(
            task, {}, {"one": "rec1"}, "2026-11-22T10:00:00+08:00",
            task_docs={"one": {"url": "https://example.feishu.cn/wiki/fromMap"}},
        )
        self.assertEqual(fields_map["飞书文档"], "https://example.feishu.cn/wiki/fromMap")
        fields_existing = sync.mirror_fields(
            task, {"飞书文档": "https://example.feishu.cn/wiki/manual"}, {"one": "rec1"}, "2026-11-22T10:00:00+08:00",
            task_docs={"one": {"url": "https://example.feishu.cn/wiki/fromMap"}},
        )
        self.assertNotIn("飞书文档", fields_existing)

    def test_lock_path_scopes_by_tasklist_guid_across_worktrees(self):
        cfg = {"tasklist_guid": "shared-list-guid"}
        a = sync.lock_path_for(cfg, Path("/tmp/worktree-a/.soar-devflow/tasks.json"))
        b = sync.lock_path_for(cfg, Path("/tmp/worktree-b/.soar-devflow/tasks.json"))
        c = sync.lock_path_for({"tasklist_guid": "other-list-guid"}, Path("/tmp/worktree-a/.soar-devflow/tasks.json"))
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_nested_task_documents_schema_and_document_url_key_supported(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "registry.json"
            cfg_path.write_text("{}", encoding="utf-8")
            (Path(tmp) / "task_documents.json").write_text(
                json.dumps({
                    "version": 1,
                    "tasks": {
                        "one": {"task_id": "SR-99", "document_url": "https://example.feishu.cn/wiki/nestedDoc"}
                    },
                }),
                encoding="utf-8",
            )
            docs = sync.load_task_documents(cfg_path)
            self.assertEqual(sync.resolve_doc_url(self.task(), task_docs=docs), "https://example.feishu.cn/wiki/nestedDoc")

    def test_normalize_config_maps_legacy_overview_and_gantt_keys(self):
        raw = {
            "overview_document_id": "ov-doc",
            "overview_node_token": "ov-node",
            "overview_url": "https://example.feishu.cn/wiki/ov-node",
            "overview_marker": "my-marker-v1",
            "ai_gantt_view_id": "vewAI",
        }
        norm = sync.normalize_config(raw)
        self.assertEqual(norm["document_id"], "ov-doc")
        self.assertEqual(norm["document_node_token"], "ov-node")
        self.assertEqual(norm["document_url"], "https://example.feishu.cn/wiki/ov-node")
        self.assertEqual(norm["ai_view_id"], "vewAI")
        self.assertTrue(norm["document_visualization"]["enabled"])
        self.assertEqual(norm["document_visualization"]["marker"], "my-marker-v1")
        self.assertTrue(norm["document_task_sections"]["enabled"])
        # Explicit opt-out is preserved
        disabled = sync.normalize_config({"document_id": "ov", "document_visualization": {"enabled": False}})
        self.assertFalse(disabled["document_visualization"]["enabled"])

    def test_reconcile_wiki_tree_moves_subtasks_under_parent_and_main_under_overview(self):
        cfg = {
            "space_id": "70001",
            "overview_node_token": "ovNode",
        }
        tasks = {
            "g-main": self.task(guid="g-main", summary="[SL-01] Main", description="见 https://example.feishu.cn/wiki/mainNode"),
            "g-sub": self.task(
                guid="g-sub",
                summary="[SL-01A] Sub",
                parent_task_guid="g-main",
                description="见 https://example.feishu.cn/wiki/subNode",
            ),
        }
        parents = {"mainNode": "wrongRoot", "subNode": "ovNode"}
        move_calls = []

        def fake_cli(config, args):
            if args[:3] == ["wiki", "spaces", "get_node"]:
                tok = __import__("json").loads(args[args.index("--params") + 1])["token"]
                return {"node": {"node_token": tok, "space_id": "70001", "parent_node_token": parents[tok]}}
            if args[:2] == ["wiki", "+move"]:
                tok = args[args.index("--node-token") + 1]
                target = args[args.index("--target-parent-token") + 1]
                move_calls.append((tok, target))
                parents[tok] = target
                return {"node": {"node_token": tok, "parent_node_token": target}}
            raise AssertionError(args)

        dry = sync.reconcile_wiki_tree(cfg, tasks, cli_fn=fake_cli, dry_run=True)
        self.assertEqual(dry["status"], "planned")
        self.assertEqual(len(dry["moved"]), 2)
        self.assertEqual(move_calls, [])

        live = sync.reconcile_wiki_tree(cfg, tasks, cli_fn=fake_cli, dry_run=False)
        self.assertEqual(live["status"], "updated")
        self.assertEqual(move_calls, [("mainNode", "ovNode"), ("subNode", "mainNode")])
        self.assertEqual(parents, {"mainNode": "ovNode", "subNode": "mainNode"})

        noop = sync.reconcile_wiki_tree(cfg, tasks, cli_fn=fake_cli, dry_run=False)
        self.assertEqual(noop["status"], "unchanged")
        self.assertEqual(noop["moved"], [])

    def test_normalize_config_rejects_colliding_process_overview_and_results_root(self):
        with self.assertRaisesRegex(ValueError, "must be separate"):
            sync.normalize_config({
                "document_node_token": "sameNode",
                "results_node_token": "sameNode",
            })
        with self.assertRaisesRegex(ValueError, "must be separate"):
            sync.normalize_config({
                "document_id": "sameDoc",
                "results_doc_id": "sameDoc",
            })
        # Distinct tokens pass cleanly
        ok = sync.normalize_config({
            "document_node_token": "ovNode",
            "results_node_token": "resNode",
        })
        self.assertEqual(ok["results_node_token"], "resNode")


if __name__ == "__main__":
    unittest.main()
