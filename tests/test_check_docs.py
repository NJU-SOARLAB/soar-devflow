"""Unit tests for check_docs.py universal documentation gatekeeper."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/soar-devflow-docs/scripts"))
import check_docs as cd


class CheckDocsTests(unittest.TestCase):
    def test_unclosed_vue_elements_detected_accurately(self):
        self.assertEqual(cd.unclosed_elements("the “<store>余量” donut"), ["store"])
        self.assertEqual(cd.unclosed_elements("missing <stage name> here"), ["stage"])
        ok = (
            "---\ntitle: <x>\n---\n`<tool>` <https://example.org> <br> <img src='a.png'> "
            "<b>bold</b> <span class='k' /> $j<i$\n\n$$\na<b\n$$\n\n```\n<store>\n```\n"
            "<!-- <draft> -->\n&lt;场景名称&gt;"
        )
        self.assertEqual(cd.unclosed_elements(ok), [])

    def test_bilingual_and_single_source_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "docs/site"
            (site / "guide").mkdir(parents=True)
            (site / "en/guide").mkdir(parents=True)
            (site / "public/img").mkdir(parents=True)
            (site / "public/img/a.png").write_bytes(b"png")

            coverage = {
                "guide/start": {
                    "section": "guide",
                    "title_zh": "开始",
                    "title_en": "Start",
                    "translation_revision": 1,
                    "anchors": ["intro"],
                }
            }
            (site / "coverage.json").write_text(json.dumps(coverage), encoding="utf-8")
            zh_body = "---\ntranslationKey: guide/start\nsourceRevision: 1\n---\n\n# 开始\n\n## 介绍 {#intro}\n\n![图](/img/a.png)\n\n" + ("正文内容。" * 80)
            en_body = "---\ntranslationKey: guide/start\nsourceRevision: 1\n---\n\n# Start\n\n## Intro {#intro}\n\n![Pic](/img/a.png)\n\n" + ("Detailed guide text. " * 30)
            (site / "guide/start.md").write_text(zh_body, encoding="utf-8")
            (site / "en/guide/start.md").write_text(en_body, encoding="utf-8")

            cfg = {
                "site_dir": "docs/site",
                "languages": ["zh", "en"],
                "root_language": "zh",
                "single_source": {"enabled": True, "allowed_prefixes": ["docs/site/"], "allowed_files": ["README.md"]},
                "quality": {"min_stub_chars": 100, "min_chars": {"zh": 200, "en": 200}, "require_visual_in": ["guide"]},
            }
            report = cd.validate(root, site, cfg)
            self.assertTrue(report["passed"])
            self.assertEqual(report["pages"], 2)

            # Anchor mismatch fails closed
            (site / "en/guide/start.md").write_text(en_body + "\n## Extra {#only-en}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Explicit anchors differ"):
                cd.validate(root, site, cfg)

            # Restore and add stray outside markdown -> fails single-source
            (site / "en/guide/start.md").write_text(en_body, encoding="utf-8")
            (root / "stray_design.md").write_text("# Stray\n\n1\n2\n3\n4\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Technical Markdown outside"):
                cd.validate(root, site, cfg)

            # <=3-line pointer to docs/site passes
            (root / "stray_design.md").write_text("Moved to `docs/site/guide/start.md`.\n", encoding="utf-8")
            self.assertTrue(cd.validate(root, site, cfg)["passed"])

            # Documenting `@include` in inline code passes, while a real VitePress include directive fails
            (site / "guide/start.md").write_text(zh_body + "\nDo not use `@include`.\n", encoding="utf-8")
            self.assertTrue(cd.validate(root, site, cfg)["passed"])
            (site / "guide/start.md").write_text(zh_body + "\n<!--@include: ../en/guide/start.md-->\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "@include"):
                cd.validate(root, site, cfg)

    def test_feishu_wiki_mode_validates_local_docs_images_and_process_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_dir = root / ".soar-devflow"
            cfg_dir.mkdir(parents=True)
            (root / "docs/figs").mkdir(parents=True)
            (root / "docs/figs/arch.png").write_bytes(b"png")
            (root / "docs/arch.md").write_text("# Architecture\n\n![Arch](figs/arch.png)\n", encoding="utf-8")

            (cfg_dir / "tasks.json").write_text(json.dumps({
                "project": "Demo",
                "document_id": "doc-overview",
                "document_node_token": "node-overview",
            }), encoding="utf-8")
            (cfg_dir / "task_documents.json").write_text(json.dumps({
                "guid-1": {"id": "PRJ-01", "doc_id": "doc-task1", "node_token": "node-task1"},
            }), encoding="utf-8")

            docs_cfg_path = cfg_dir / "docs.json"
            cfg = {
                "mode": "feishu-wiki",
                "local_docs_dirs": ["docs"],
                "feishu_wiki": {
                    "space_id": "70001",
                    "parent_node_token": "node-hub",
                    "root_node_token": "node-results",
                    "root_doc_id": "doc-results",
                    "root_url": "https://example.feishu.cn/wiki/node-results",
                    "process_overview_node_token": "node-overview",
                },
                "separation": {
                    "enforce_separate_from_process": True,
                    "disallowed_parent_tokens": ["node-overview"],
                },
                "documents": [
                    {
                        "local_path": "docs/arch.md",
                        "title": "Architecture",
                        "category": "reference",
                        "node_token": "node-arch",
                        "doc_id": "doc-arch",
                        "parent_node_token": "node-results",
                        "url": "https://example.feishu.cn/wiki/node-arch",
                    }
                ],
            }
            report = cd.validate_feishu_wiki(root, cfg, config_path=docs_cfg_path)
            self.assertTrue(report["passed"])
            self.assertEqual(report["mode"], "feishu-wiki")
            self.assertEqual(report["registered_documents"], 1)

            # Mixing a result doc under process overview fails closed
            bad_cfg = json.loads(json.dumps(cfg))
            bad_cfg["documents"][0]["parent_node_token"] = "node-overview"
            with self.assertRaisesRegex(ValueError, "mixes result documentation into process-management tree"):
                cd.validate_feishu_wiki(root, bad_cfg, config_path=docs_cfg_path)

            # Reusing a task doc as a result doc fails closed
            bad_cfg2 = json.loads(json.dumps(cfg))
            bad_cfg2["documents"][0]["node_token"] = "node-task1"
            with self.assertRaisesRegex(ValueError, "mixes result documentation into process-management tree"):
                cd.validate_feishu_wiki(root, bad_cfg2, config_path=docs_cfg_path)

            # Missing local image fails closed
            (root / "docs/arch.md").write_text("# Architecture\n\n![Missing](figs/missing.png)\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Missing local image"):
                cd.validate_feishu_wiki(root, cfg, config_path=docs_cfg_path)


if __name__ == "__main__":
    unittest.main()
