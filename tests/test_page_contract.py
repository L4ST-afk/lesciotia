"""逐页契约闸的正反例；只写临时目录，不碰库内正本。"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check-page-contract.py"
SPEC = importlib.util.spec_from_file_location("check_page_contract", SCRIPT)
contract = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(contract)


def page(number=1, slug="growth", layout="data", page_type="data", style="",
         visual="一根上升折线，右侧留白放指标", refs=""):
    lines = [
        f"# {number:02d} · 增长曲线与三个硬指标",
        "",
        f"- **type**: {page_type}",
        "- **archetype**: pitch",
        f"- **layout**: {layout}",
        "- **title**: 一年 8 倍，不靠补贴",
        "- **points**:",
        "  1. 周活 12K → 96K",
        "  2. 付费转化 4.7%",
        f"- **visual**: {visual}",
    ]
    if style:
        lines.insert(4, f"- **style**: {style}")
    if refs:
        lines.append(f"- **refs**: {refs}")
    return "\n".join(lines) + "\n"


class PageContract(unittest.TestCase):
    def make_pages(self, text=None, name="01-growth.md", **page_kwargs):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        pages = root / "pages"
        pages.mkdir()
        if text is None:
            text = page(**page_kwargs)
        (pages / name).write_text(text, encoding="utf-8")
        self.addCleanup(tmp.cleanup)
        return root, pages

    def test_all_three_exits_pass_and_route_is_explicit(self):
        _, pages = self.make_pages()
        report = contract.inspect(pages, ["A", "B", "C"])
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["pages"], 1)
        self.assertEqual(len(report["source_sha256"]), 64)
        self.assertEqual(report["routes"][0]["c_to"], ["kpi"])
        self.assertTrue(report["routes"][0]["degraded"])

    def test_unknown_layout_is_rejected_not_silently_replaced(self):
        _, pages = self.make_pages(page(layout="invented"))
        report = contract.inspect(pages, ["B"])
        self.assertFalse(report["ok"])
        self.assertIn("B1", {f["code"] for f in report["findings"]})

    def test_unknown_style_is_not_accepted_as_a_new_variant(self):
        _, pages = self.make_pages(style="data-new-invented")
        report = contract.inspect(pages, ["B"])
        self.assertFalse(report["ok"])
        self.assertIn("B3", {f["code"] for f in report["findings"]})

    def test_c_rejects_unknown_type_instead_of_silent_fallback(self):
        _, pages = self.make_pages(page_type="unknown-page-type")
        report = contract.inspect(pages, ["C"])
        self.assertIn("C4", {f["code"] for f in report["findings"]})

    def test_native_c_type_conflicting_with_style_route_is_rejected(self):
        _, pages = self.make_pages(page_type="kpi", style="data-table")
        report = contract.inspect(pages, ["C"])
        self.assertIn("C6", {f["code"] for f in report["findings"]})

    def test_a_requires_visual(self):
        _, pages = self.make_pages(visual="")
        report = contract.inspect(pages, ["A"])
        self.assertIn("A1", {f["code"] for f in report["findings"]})

    def test_missing_local_ref_is_named(self):
        _, pages = self.make_pages(refs="[增长看板](assets/missing.csv)")
        report = contract.inspect(pages, ["B"])
        self.assertIn("R1", {f["code"] for f in report["findings"]})

    def test_existing_local_ref_passes(self):
        root, pages = self.make_pages(refs="[增长看板](assets/growth.csv)")
        (root / "assets").mkdir()
        (root / "assets" / "growth.csv").write_text("month,value\n1,12\n", encoding="utf-8")
        report = contract.inspect(pages, ["B"])
        self.assertNotIn("R1", {f["code"] for f in report["findings"]})

    def test_non_numbered_markdown_cannot_disappear(self):
        _, pages = self.make_pages(name="notes.md")
        report = contract.inspect(pages, ["B"])
        self.assertIn("C0", {f["code"] for f in report["findings"]})

    def test_number_gap_and_duplicate_slug_are_reported(self):
        _, pages = self.make_pages()
        (pages / "03-growth.md").write_text(page(3), encoding="utf-8")
        report = contract.inspect(pages, ["B"])
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("C1", codes)

    def test_broken_field_line_is_not_silently_ignored(self):
        _, pages = self.make_pages()
        with (pages / "01-growth.md").open("a", encoding="utf-8") as fh:
            fh.write("- **notes** : 这个字段旧解析器会漏掉\n")
        report = contract.inspect(pages, ["B"])
        self.assertIn("C3", {f["code"] for f in report["findings"]})

    def test_source_hash_changes_with_page_bytes(self):
        _, pages = self.make_pages()
        first = contract.inspect(pages, ["B"])["source_sha256"]
        (pages / "01-growth.md").write_text(page().replace("8 倍", "9 倍"), encoding="utf-8")
        second = contract.inspect(pages, ["B"])["source_sha256"]
        self.assertNotEqual(first, second)

    def test_emit_spec_bridges_b_style_and_preserves_source_type(self):
        for kwargs, expected_type in (({}, "data-stat"), ({"style": "data-table"}, "data-table")):
            _, pages = self.make_pages(**kwargs)
            with tempfile.TemporaryDirectory() as td:
                out = Path(td) / "deck.json"
                run = subprocess.run([sys.executable, str(ROOT / "scripts" / "check-prose.py"),
                                      str(pages), "--emit-spec", str(out), "--json"],
                                     capture_output=True, text=True, timeout=30)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                emitted = json.loads(out.read_text(encoding="utf-8"))["slides"][0]
                self.assertEqual(emitted["type"], expected_type)
                self.assertEqual(emitted["source_type"], "data")
                self.assertEqual(emitted["layout"], "data")

    def test_cli_json_and_exit_codes(self):
        _, pages = self.make_pages()
        good = subprocess.run([sys.executable, str(SCRIPT), str(pages), "--exit", "B", "--json"],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        self.assertTrue(json.loads(good.stdout.splitlines()[-1])["ok"])
        (pages / "01-growth.md").write_text(page(layout="not-a-family"), encoding="utf-8")
        bad = subprocess.run([sys.executable, str(SCRIPT), str(pages), "--exit", "B", "--json"],
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
        missing = subprocess.run([sys.executable, str(SCRIPT), str(pages / "none"), "--exit", "B"],
                                 capture_output=True, text=True, timeout=30)
        self.assertEqual(missing.returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
