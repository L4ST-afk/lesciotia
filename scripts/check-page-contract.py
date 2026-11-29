#!/usr/bin/env python3
"""逐页契约闸：同一份 pages/ 正本，按 A/B/C 出口分别判定能否派生。

只读，不替作者选版，不改正本，也不生成第二份 spec。它补的是成稿闸之前的一层：
页文件有没有被静默漏掉、字段有没有写坏、梁架是不是真存在、出口词表是否匹配、
本地引用是否可达，以及 C 出口会退成什么页型。

用法：
  python3 scripts/check-page-contract.py pages/ --exit B
  python3 scripts/check-page-contract.py pages/ --exit A --exit B --exit C --json

退出码：0 全部通过；1 有契约错误；2 输入或环境没跑成。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAMILIES = ROOT / "assets" / "layouts" / "_families.json"
PAGE_RE = re.compile(r"^(\d{2})-([a-z0-9][a-z0-9-]*)\.md$")
HEAD_RE = re.compile(r"^#\s+(\d+)\s*·\s*(.+?)\s*$")
BROKEN_FIELD_RE = re.compile(r"^\s*-\s*\*\*[^*]+\*\*\s*:")
REF_LINK_RE = re.compile(r"\[([^]]+)]\(([^)]+)\)")
REF_PATH_RE = re.compile(r"\(([^()]+\.[A-Za-z0-9]{1,8}(?:[?#][^()]*)?)\)")


def _load_parser():
    path = ROOT / "scripts" / "check-prose.py"
    spec = importlib.util.spec_from_file_location("lesciotia_check_prose", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_page_types():
    path = ROOT / "scripts" / "page_types.py"
    spec = importlib.util.spec_from_file_location("lesciotia_page_types", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return tuple(module.PAGE_TYPES)


def _finding(code, page, field, message):
    return {"code": code, "page": page, "field": field, "message": message}


def _refs(value):
    if isinstance(value, list):
        raw = " ".join(str(x) for x in value)
    else:
        raw = str(value or "")
    links = [m.group(2) for m in REF_LINK_RE.finditer(raw)]
    if links:
        return links
    return [m.group(1) for m in REF_PATH_RE.finditer(raw)]


def inspect(pages_dir: Path, exits: list[str]) -> dict:
    findings = []
    routes = []
    if not pages_dir.is_dir():
        return {"ok": False, "error": f"pages 目录不存在：{pages_dir}", "findings": []}

    try:
        families = json.loads(FAMILIES.read_text(encoding="utf-8"))["families"]
        page_types = _load_page_types()
        parser = _load_parser()
    except Exception as exc:
        return {"ok": False, "error": f"契约正本读不了：{exc}", "findings": []}

    all_md = sorted(pages_dir.glob("*.md"))
    files = []
    for path in all_md:
        match = PAGE_RE.match(path.name)
        if not match:
            findings.append(_finding("C0", path.name, "filename",
                                     "不是 NN-slug.md；普通加载会漏掉它，本闸不许静默跳过"))
            continue
        files.append((path, int(match.group(1)), match.group(2)))
    if not files:
        findings.append(_finding("C0", "-", "pages", "没有可校验的 NN-slug.md"))

    expected = list(range(1, len(files) + 1))
    actual = [number for _, number, _ in files]
    if actual != expected:
        findings.append(_finding("C1", "-", "NN",
                                 f"页号应连续为 {expected}，实为 {actual}"))
    slugs = [slug for _, _, slug in files]
    duplicates = sorted({slug for slug in slugs if slugs.count(slug) > 1})
    if duplicates:
        findings.append(_finding("C1", "-", "slug", f"slug 重复：{duplicates}"))

    digest = hashlib.sha256()
    for path, number, slug in files:
        raw = path.read_bytes()
        digest.update(path.name.encode("utf-8") + b"\0" + raw + b"\0")
        text = raw.decode("utf-8")
        page = path.name
        head = next((HEAD_RE.match(line) for line in text.splitlines() if HEAD_RE.match(line)), None)
        if not head:
            findings.append(_finding("C2", page, "H1", "缺 `# NN · 标题` 页头"))
        elif int(head.group(1)) != number:
            findings.append(_finding("C2", page, "H1",
                                     f"页头编号 {head.group(1)} 与文件名 {number:02d} 不符"))
        for line in text.splitlines():
            if BROKEN_FIELD_RE.match(line) and not parser.PAGE_FIELD_RE.match(line):
                findings.append(_finding("C3", page, "field",
                                         f"字段行写法无法解析：{line.strip()}"))

        try:
            data = parser.parse_page_md(text)
        except Exception as exc:
            findings.append(_finding("C3", page, "parse", f"页面解析失败：{exc}"))
            continue
        layout = str(data.get("layout") or "").strip()
        style = str(data.get("style") or "").strip()
        page_type = str(data.get("type") or "").strip()

        if "A" in exits and not str(data.get("visual") or "").strip():
            findings.append(_finding("A1", page, "visual", "A 影像件缺画面描述"))
        if "B" in exits:
            if not layout:
                findings.append(_finding("B1", page, "layout", "B 网页件缺梁架族名"))
            elif layout not in families:
                findings.append(_finding("B1", page, "layout",
                                         f"梁架族 `{layout}` 不在 _families.json；先查族与参数，不新造暗名"))
            # type 与 layout 分工：type 可沿用 C 的 bullets/kpi 等页型，layout 必须是 B 族名。
            # 只有 type 被当作族名用、且 layout 又缺失时才报词表错误。
            if not layout and page_type and page_type not in families:
                findings.append(_finding("B2", page, "type",
                                         f"`{page_type}` 既不是 B 梁架族，也不能替代缺失的 layout"))
        if layout in families:
            family = families[layout]
            styles = family.get("styles") or []
            if style and style not in styles:
                findings.append(_finding("B3", page, "style",
                                         f"`{layout}/{style}` 不存在；该族现有式为 {styles}"))
            selected_style = style or (styles[0] if styles else "")
            if "C" in exits:
                fallback = ((family.get("c_fallback") or {}).get("by_style") or {}).get(selected_style)
                if not fallback:
                    findings.append(_finding("C5", page, "c_fallback",
                                             f"`{layout}/{selected_style}` 缺逐式 C 降级声明"))
                    c_to, c_note = [], ""
                else:
                    c_to = fallback.get("to") or []
                    c_note = fallback.get("note") or ""
                    if not c_to or any(target not in page_types for target in c_to) or not c_note.strip():
                        findings.append(_finding("C5", page, "c_fallback",
                                                 f"`{layout}/{selected_style}` 的 C 降级目标或丢失项说明不完整"))
                # 双词表并存时，layout/style 的 c_fallback 是显式跨词表桥；
                # 没有这条桥才要求 type 本身属于 C 词表，绝不静默换型。
                if page_type not in page_types and page_type != layout:
                    findings.append(_finding("C4", page, "type",
                                             f"C 页型 `{page_type}` 不在 page_types.py；c_fallback 只桥接 layout/type 同族的写法，不替未知 type 兜底"))
                if page_type in page_types and c_to and c_to != [page_type]:
                    findings.append(_finding("C6", page, "type/c_fallback",
                                             f"原生 C 页型 `{page_type}` 与 `{layout}/{selected_style}` 的降级目标 {c_to} 冲突；先统一正本写法"))
                routes.append({"page": page, "layout": layout, "style": selected_style,
                               "c_to": c_to, "c_note": c_note,
                               "degraded": bool(c_to and c_to != [page_type])})
        elif "C" in exits:
            if page_type not in page_types:
                findings.append(_finding("C4", page, "type",
                                         f"C 页型 `{page_type}` 不在 page_types.py"))
            routes.append({"page": page, "layout": layout, "style": style,
                           "c_to": [], "c_note": "无有效梁架，无法判定 C 路由", "degraded": True})

        for ref in _refs(data.get("source") or data.get("refs")):
            if re.match(r"^[a-z][a-z0-9+.-]*://", ref, re.I) or ref.startswith("#"):
                continue
            clean = ref.split("#", 1)[0].split("?", 1)[0]
            if clean and not (pages_dir.parent / clean).is_file():
                findings.append(_finding("R1", page, "refs",
                                         f"本地引用不存在：{ref}（相对 {pages_dir.parent.name}/）"))

    return {
        "ok": not findings,
        "pages": len(files),
        "exits": exits,
        "source_sha256": digest.hexdigest() if files else None,
        "findings": findings,
        "routes": routes,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="逐页契约闸：A/B/C 出口、梁架、引用与降级路由")
    ap.add_argument("pages", help="pages/ 目录")
    ap.add_argument("--exit", dest="exits", action="append", choices=("A", "B", "C"),
                    required=True, help="要校验的出口；可重复")
    ap.add_argument("--json", action="store_true", help="末行输出机器可读报告")
    args = ap.parse_args()
    exits = list(dict.fromkeys(args.exits))
    try:
        report = inspect(Path(args.pages), exits)
    except Exception as exc:
        print(f"✗ 没跑成：{exc}", file=sys.stderr)
        return 2
    if report.get("error"):
        print(f"✗ {report['error']}", file=sys.stderr)
        return 2
    for item in report["findings"]:
        print(f"✗ {item['code']} {item['page']} {item['field']}：{item['message']}")
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(f"逐页契约闸：{report['pages']} 页，出口 {','.join(exits)}，"
              f"问题 {len(report['findings'])} —— {'可以派生' if report['ok'] else '不许派生'}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
