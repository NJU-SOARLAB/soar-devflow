"""Unit tests for init_feishu_docs.py standalone Feishu Wiki result-doc tree initializer."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/soar-devflow-setup/scripts"))
import init_feishu_docs as docs_init


class InitFeishuDocsTests(unittest.TestCase):
    def _make_args(self, target: Path, **overrides) -> argparse.Namespace:
        defaults = dict(
            target=target,
            project=None,
            title=None,
            profile=None,
            space_id=None,
            parent_node_token=None,
            personal_drive=False,
            local_docs_dir="docs",
            config_path=".soar-devflow/docs.json",
            tasks_config=None,
            link_tasks_config=False,
            force=False,
            dry_run=False,
        )
        defaults.update(overrides)
        return argparse.Namespace(**defaults)

    def test_inherits_hub_parent_as_sibling_and_rejects_process_overview_or_task_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            cfg_dir = repo / ".soar-devflow"
            cfg_dir.mkdir(parents=True)
            (cfg_dir / "tasks.json").write_text(json.dumps({
                "project": "Lunar SLAM",
                "profile": "team",
                "space_id": "70001",
                "hub_node_token": "node-hub",
                "hub_url": "https://example.feishu.cn/wiki/node-hub",
                "document_id": "doc-overview",
                "document_node_token": "node-overview",
                "document_url": "https://example.feishu.cn/wiki/node-overview",
            }), encoding="utf-8")
            (cfg_dir / "task_documents.json").write_text(json.dumps({
                "guid-1": {"id": "SL-01", "doc_id": "doc-sl01", "node_token": "node-sl01"},
            }), encoding="utf-8")

            spec = docs_init.resolve_spec(self._make_args(repo))
            self.assertEqual(spec["project"], "Lunar SLAM")
            self.assertEqual(spec["parent_node_token"], "node-hub")
            plan = docs_init.plan_summary(spec)
            self.assertTrue(plan["dry_run"])
            self.assertEqual(plan["mode"], "feishu-wiki")
            self.assertTrue(plan["planned_remote_resources"]["isolated_from_process_overview"])

            # Attempting to place result docs inside process overview fails closed
            with self.assertRaisesRegex(ValueError, "Refusing to mix result docs into process management"):
                docs_init.resolve_spec(self._make_args(repo, parent_node_token="node-overview"))

            # Attempting to place result docs inside a task doc fails closed
            with self.assertRaisesRegex(ValueError, "Refusing to mix result docs into process management"):
                docs_init.resolve_spec(self._make_args(repo, parent_node_token="node-sl01"))

    def test_bootstrap_creates_wiki_result_root_writes_docs_json_and_optionally_links_tasks(self):
        created_nodes = []
        updated_docs = {}

        def fake_cli(profile, args, cwd=None):
            cmd = tuple(args[:2])
            if cmd == ("wiki", "+node-create"):
                created_nodes.append((profile, args))
                return {
                    "node_token": "node-results",
                    "obj_token": "doc-results",
                    "url": "https://example.feishu.cn/wiki/node-results",
                }
            if cmd == ("docs", "+update"):
                updated_docs[args[args.index("--doc") + 1]] = args[args.index("--content") + 1]
                return {"result": "success"}
            raise AssertionError(f"Unexpected command: {args}")

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            cfg_dir = repo / ".soar-devflow"
            cfg_dir.mkdir(parents=True)
            tasks_path = cfg_dir / "tasks.json"
            tasks_path.write_text(json.dumps({
                "project": "Lunar SLAM",
                "profile": "team",
                "space_id": "70001",
                "hub_node_token": "node-hub",
                "hub_url": "https://example.feishu.cn/wiki/node-hub",
                "document_id": "doc-overview",
                "document_node_token": "node-overview",
                "document_url": "https://example.feishu.cn/wiki/node-overview",
            }), encoding="utf-8")

            spec = docs_init.resolve_spec(self._make_args(
                repo,
                local_docs_dir="docs,lunar/docs",
                link_tasks_config=True,
            ))
            res = docs_init.bootstrap(spec, cli_fn=fake_cli)
            self.assertEqual(res["mode"], "feishu-wiki")
            self.assertEqual(res["results_node_token"], "node-results")
            self.assertTrue(res["tasks_config_updated"])

            # Verify wiki node was created as a sibling under node-hub
            self.assertEqual(len(created_nodes), 1)
            _, cargs = created_nodes[0]
            self.assertIn("--parent-node-token", cargs)
            self.assertEqual(cargs[cargs.index("--parent-node-token") + 1], "node-hub")

            # Verify root body explains strict boundary & links back to process overview
            root_xml = updated_docs["doc-results"]
            self.assertIn("结果管理文档树", root_xml)
            self.assertIn("https://example.feishu.cn/wiki/node-overview", root_xml)

            docs_cfg = json.loads((cfg_dir / "docs.json").read_text(encoding="utf-8"))
            self.assertEqual(docs_cfg["mode"], "feishu-wiki")
            self.assertEqual(docs_cfg["local_docs_dirs"], ["docs", "lunar/docs"])
            self.assertEqual(docs_cfg["feishu_wiki"]["root_node_token"], "node-results")
            self.assertIn("node-overview", docs_cfg["separation"]["disallowed_parent_tokens"])

            tasks_cfg = json.loads(tasks_path.read_text(encoding="utf-8"))
            self.assertEqual(tasks_cfg["docs_mode"], "feishu-wiki")
            self.assertEqual(tasks_cfg["results_node_token"], "node-results")
            self.assertEqual(tasks_cfg["results_url"], "https://example.feishu.cn/wiki/node-results")


if __name__ == "__main__":
    unittest.main()
