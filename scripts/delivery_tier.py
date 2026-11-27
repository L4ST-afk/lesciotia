#!/usr/bin/env python3
"""出件档位路由：有图像工具链就走渲染档，没有就走纯文本档。

## 为什么有这个脚本

来雪亭的 deck 校验分两档，判的不是同一件事：

  · **渲染档**——`check-fit.py` 用 headless Chrome 打开页面，量「字有没有掉出画布」；
    `export-pptx.py` 用 python-pptx 出可编辑 PPTX；`check-pptx-hygiene.py` 复查成品。
    这些都要外部件：浏览器、python-pptx、Pillow、字体工具。
  · **纯文本档**——`check-deck-sync.py`（主题指纹是否还新）、`check_doc_claims.py`
    （正文宣称与产物是否对得上）、`build-deck.py`（单文件内联）。全是标准库。

两档判不了同一件事，所以**降级不是等价替换**。本脚本把这件事说清楚：探测到工具链
就走渲染档，探测不到就走纯文本档，并把「这一档判不了什么」逐条写进报告。
⛔ 不许让调用方以为纯文本档过了就等于装得下。

## 三层判据

  ① 核心：纯文本档永远可跑，零依赖（纯标准库），不需要浏览器、不需要 python-pptx。
  ② 增强：探测到 Chrome + python-pptx 时渲染档可用，报告标 `rendered: true`。
  ③ 降级：探测不到就静默走纯文本档，只在报告里记一行「增强未启用：缺 X」，
     ⛔ 不报错、不改退出码、不假装量过。

## 丢了什么（⛔ 不粉饰）

  - 装得下（F1–F4）：字有没有越出画布、有没有被圆角切掉——只有渲染过才有。
  - 可编辑 PPTX 与 morph 同名对象：没有 python-pptx 就出不了，也没有近似替代。
  - 断行锁定：没有 Pillow／字体文件就量不出字宽，收件人那边会重排。

## 用法

    python3 scripts/delivery_tier.py                  # 自动选档并跑
    python3 scripts/delivery_tier.py --json
    python3 scripts/delivery_tier.py --require-rendered   # 缺件即失败（CI 用）
    python3 scripts/delivery_tier.py --self-test

退出码：0 所选档全过／1 所选档有发现／2 用法错／3 自检判反失败／4 要求渲染档但缺件。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent

# 纯文本档：只依赖标准库，永远可跑。
TEXT_CHECKS = [
    ("check-deck-sync.py", "内联主题指纹是否还新"),
    ("check_doc_claims.py", "正文宣称与产物是否对得上"),
]

# 渲染档能判、纯文本档判不了的东西。⛔ 这张表是给交付方看的，不是装饰。
RENDER_ONLY = [
    "装得下 F1–F4：字有没有越出画布、有没有被圆角切掉（要真渲染）",
    "可编辑 PPTX 出件与 morph 同名对象（要 python-pptx）",
    "断行锁定：量字宽决定在哪断（要 Pillow 与字体文件）",
]


def find_chrome() -> str | None:
    env = __import__("os").environ.get("CHROME_BIN")
    if env and Path(env).is_file():
        return env
    for path in (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ):
        if Path(path).is_file():
            return path
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _has_module(name: str) -> bool:
    """只查能不能导入，⛔ 不装包、不联网。"""
    try:
        __import__(name)
        return True
    except Exception:
        return False


def probe() -> dict:
    chrome = find_chrome()
    pptx = _has_module("pptx")
    pil = _has_module("PIL")
    missing = []
    if not chrome:
        missing.append("Chrome/Chromium")
    if not pptx:
        missing.append("python-pptx")
    return {
        "chrome": chrome,
        "pptx": pptx,
        "pillow": pil,
        "rendered": bool(chrome and pptx),
        "why": ("缺 " + "、".join(missing)) if missing else None,
    }


def run_text_checks() -> list:
    results = []
    for script, _purpose in TEXT_CHECKS:
        path = HERE / script
        if not path.exists():
            results.append({"gate": script, "code": 2, "summary": "脚本不在盘"})
            continue
        r = subprocess.run([sys.executable, str(path)], capture_output=True, text=True, timeout=300)
        tail = (r.stdout or r.stderr or "").strip().splitlines()
        results.append({"gate": script, "code": r.returncode, "summary": tail[-1] if tail else ""})
    return results


def run_rendered() -> list:
    results = []
    fit = HERE / "check-fit.py"
    if fit.exists():
        r = subprocess.run([sys.executable, str(fit), "--json"], capture_output=True, text=True, timeout=900)
        tail = (r.stdout or r.stderr or "").strip().splitlines()
        results.append({"gate": "check-fit.py", "code": r.returncode, "summary": tail[-1] if tail else ""})
    else:
        results.append({"gate": "check-fit.py", "code": 2, "summary": "脚本不在盘"})
    return results


def route(require_rendered: bool = False) -> dict:
    state = probe()
    report = {
        "rendered": state["rendered"],
        "why": state["why"],
        "pillow": state["pillow"],
        "lost": [] if state["rendered"] else list(RENDER_ONLY),
        "checks": [],
    }

    if require_rendered and not state["rendered"]:
        report["status"] = "blocked"
        report["message"] = "要求渲染档但探测不到：" + (state["why"] or "未知")
        return report

    report["checks"] = run_rendered() if state["rendered"] else run_text_checks()
    codes = [c["code"] for c in report["checks"]]
    if any(c == 1 for c in codes):
        report["status"] = "findings"
    elif any(c == 2 for c in codes):
        report["status"] = "incomplete"
    else:
        report["status"] = "pass"
    return report


def self_test() -> int:
    """变异自证：把 Chrome 探测强制置空，必须转纯文本档并自报缺件。"""
    global find_chrome
    original = find_chrome
    try:
        find_chrome = lambda: None  # noqa: E731
        state = probe()
        if state["rendered"]:
            print("[SELF-TEST] 变异失败：屏蔽浏览器后仍报渲染档可用")
            return 3
        if not state["why"] or "Chrome" not in state["why"]:
            print("[SELF-TEST] 变异失败：降级原因没写清")
            return 3
    finally:
        find_chrome = original
    print("[SELF-TEST] 屏蔽浏览器后转纯文本档且自报缺件 ✓（路由有牙）")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="出件档位路由：有工具链跑渲染，没有退纯文本")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--require-rendered", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()

    report = route(args.require_rendered)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        mode = "渲染档" if report["rendered"] else "纯文本档（降级）"
        print("出件闸：%s" % mode)
        if report["why"]:
            print("   增强未启用：%s" % report["why"])
        if not report["pillow"] and report["rendered"]:
            print("   · Pillow 不在盘：断行锁定不可用，收件人那边可能重排")
        for check in report["checks"]:
            mark = "✓" if check["code"] == 0 else ("✗" if check["code"] == 1 else "·")
            print("   %s %s（rc=%d）%s" % (mark, check["gate"], check["code"], check["summary"]))
        if report["lost"]:
            print("   本档判不了（⛔ 不等于量过）：")
            for line in report["lost"]:
                print("   · " + line)

    if report["status"] == "blocked":
        print("❌ " + report["message"], file=sys.stderr)
        return 4
    return {"pass": 0, "findings": 1, "incomplete": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
