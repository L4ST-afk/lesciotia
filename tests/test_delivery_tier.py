"""出件档位判据：有工具链走渲染档，没有就走纯文本档并自报丢了什么。

跑法：python3 scripts/delivery_tier.py --self-test
      python3 -m unittest discover -s tests -q
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import delivery_tier  # noqa: E402


class DeliveryTier(unittest.TestCase):
    def test_self_test_has_teeth(self):
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "delivery_tier.py"), "--self-test"],
            capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_probe_names_what_is_missing(self):
        state = delivery_tier.probe()
        self.assertIn("rendered", state)
        if state["rendered"]:
            self.assertIsNone(state["why"])
        else:
            # 降级不是错误，但必须留一行原因，⛔ 不许静默。
            self.assertTrue(state["why"])

    def test_text_tier_reports_what_it_cannot_judge(self):
        original = delivery_tier.find_chrome
        try:
            delivery_tier.find_chrome = lambda: None
            report = delivery_tier.route()
        finally:
            delivery_tier.find_chrome = original
        self.assertFalse(report["rendered"])
        self.assertTrue(report["why"])
        joined = " ".join(report["lost"])
        # 三件纯文本档判不了的事必须逐条列出。
        self.assertIn("装得下", joined)
        self.assertIn("PPTX", joined)
        self.assertIn("断行", joined)

    def test_require_rendered_blocks_when_toolchain_absent(self):
        original = delivery_tier.find_chrome
        try:
            delivery_tier.find_chrome = lambda: None
            report = delivery_tier.route(require_rendered=True)
        finally:
            delivery_tier.find_chrome = original
        self.assertEqual(report["status"], "blocked")

    def test_findings_and_incomplete_are_distinct(self):
        original = delivery_tier.find_chrome
        try:
            delivery_tier.find_chrome = lambda: None
            report = delivery_tier.route()
        finally:
            delivery_tier.find_chrome = original
        self.assertIn(report["status"], {"pass", "findings", "incomplete"})
        codes = [c["code"] for c in report["checks"]]
        if 1 in codes:
            self.assertEqual(report["status"], "findings")
        elif 2 in codes:
            self.assertEqual(report["status"], "incomplete")

    def test_json_report_is_serialisable(self):
        original = delivery_tier.find_chrome
        try:
            delivery_tier.find_chrome = lambda: None
            report = delivery_tier.route()
        finally:
            delivery_tier.find_chrome = original
        json.dumps(report, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
