#!/usr/bin/env python3
"""几何三出口对账闸（P0 骨架）。

判据见 references/geometry-exits.md。本闸只读不排版：几何一律不自动改。

P0 范围（三条硬判据 + 声明覆盖）：
  G1c  图片圆角：读 roundRect 的 adj，反算 r，与源 deck 的 --radius 换算值比对
  G9   bento 主图：主图宽 / 页宽 = 0.60 ± 0.01
  G10  图片不裁：图片纵横比与源图差 ≤ 0.5%
  声明  每处降级都要有 schema 六字段行（出口/对象/丢失项/原因/替代物/版本）

坐标系（⛔ 别靠注释，靠这张表）：
  CSS 画布   1920×1080 px   （assets/base.css:101 .deck 默认值）
  PPT 画布   1600×900  px   （scripts/export-pptx.py:69 CANVAS_W/H，PX_PER_IN=120）
  换算       CSS px × (1600/1920) = PPT px；PPT px / 120 = inch
  于是 CSS 的 --radius:18px ⇒ PPT 15.0px ⇒ 0.125in ⇒ 114300 EMU。
  实测（2026-11-25）：examples/pptx/wash-sample.pptx 画布 12192000×6858000 EMU
  = 13.333×7.5 in = 1600×900 px，与上表一致。

退出码（三态，与库内既有 0/1/2 约定一致，2 带子码）：
  0   无 FAIL，且声明覆盖完整
  1   有 FAIL（含「该有声明却没有」）
  2a  没跑成 · 环境错（缺 python-pptx、读不开文件）
  2b  没跑成 · 输入错（两件不同册、页数不符、版本不匹配）
  ⛔ 数据错一律走 1，不许伪装成 2。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ── 坐标系常量（与 export-pptx.py 对齐；改那边必须同步改这里）────────────────
CANVAS_W, CANVAS_H = 1600, 900          # PPT 侧 px
PX_PER_IN = 120.0
EMU_PER_IN = 914400
EMU_PER_PX = EMU_PER_IN / PX_PER_IN     # 7620

CSS_CANVAS_W, CSS_CANVAS_H = 1920, 1080  # assets/base.css:101
CSS_TO_PPT = CANVAS_W / CSS_CANVAS_W      # 0.8333…

# ── 判据阈值 ────────────────────────────────────────────────────────────────
G1C_TOLERANCE_PX = 0.5      # 圆角半径差 ≤0.5px（PPT 侧 px）
G9_TARGET, G9_TOL = 0.60, 0.01
G10_TOL = 0.005             # 纵横比相对差 ≤0.5%

# ── 降级声明 schema 六字段 ──────────────────────────────────────────────────
DECL_FIELDS = ("出口", "对象", "丢失项", "原因", "替代物", "版本")

# 已知的「该有声明」对象：这些 G 编号若在产物里缺失，必须有声明行
DECLARABLE = ("G4", "G5", "G6", "G8", "G11", "G12", "G15")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _emu_to_px(v) -> float | None:
    return None if v is None else v / EMU_PER_PX


def _iter_shapes(shapes, in_group=False):
    """递归产出 (shape, in_group)。组合内子形状坐标是组内坐标系。"""
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for sh in shapes:
        yield sh, in_group
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _iter_shapes(sh.shapes, True)


def _prst_geom(shape):
    """返回 (prst 名, adj 值或 None)。非预设几何返回 (None, None)。"""
    spPr = getattr(shape._element, "spPr", None)
    if spPr is None:
        return None, None
    for g in spPr.findall("{http://schemas.openxmlformats.org/drawingml/2006/main}prstGeom"):
        prst = g.get("prst")
        adj = None
        for gd in g.iter():
            if _local(gd.tag) == "gd" and gd.get("name") == "adj":
                fmla = gd.get("fmla", "")
                m = re.match(r"val\s+(-?\d+)", fmla)
                if m:
                    adj = int(m.group(1))
        return prst, adj
    return None, None


def _is_picture(shape) -> bool:
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    return shape.shape_type == MSO_SHAPE_TYPE.PICTURE


# ── 三条硬判据 ──────────────────────────────────────────────────────────────

def check_g1c(prs, css_radius_px: float) -> list[dict]:
    """G1c 图片圆角：roundRect 的 adj 反算 r，与 CSS --radius 换算值比对。

    只有 prstGeom=roundRect 的图片才判——其它预设几何（rect、ellipse）不适用。
    """
    out = []
    expect_ppt_px = css_radius_px * CSS_TO_PPT
    for idx, slide in enumerate(prs.slides, 1):
        for sh, in_group in _iter_shapes(slide.shapes):
            if in_group or not _is_picture(sh):
                continue
            prst, adj = _prst_geom(sh)
            if prst != "roundRect":
                continue
            w_px = _emu_to_px(sh.width)
            h_px = _emu_to_px(sh.height)
            if not w_px or not h_px:
                out.append({
                    "check": "G1c", "page": idx, "shape": sh.name, "verdict": "FAIL",
                    "msg": "图片宽或高为 0，无法反算圆角",
                })
                continue
            if adj is None:
                out.append({
                    "check": "G1c", "page": idx, "shape": sh.name, "verdict": "FAIL",
                    "msg": "roundRect 缺 adj，等价于直角",
                })
                continue
            # adj 口径：adj = min(0.5, r/min(w,h)) * 100000
            r_px = adj / 100000.0 * min(w_px, h_px)
            diff = abs(r_px - expect_ppt_px)
            verdict = "PASS" if diff <= G1C_TOLERANCE_PX else "FAIL"
            out.append({
                "check": "G1c", "page": idx, "shape": sh.name, "verdict": verdict,
                "adj": adj, "r_ppt_px": round(r_px, 3),
                "expect_ppt_px": round(expect_ppt_px, 3),
                "diff_px": round(diff, 3),
                "msg": f"adj={adj} → r={r_px:.2f}px，期望 {expect_ppt_px:.2f}px，差 {diff:.2f}px",
            })
    return out


def check_g9(prs) -> list[dict]:
    """G9 bento 主图：主图宽 / 页宽 = 0.60 ± 0.01。

    识别口径：页内最宽的图片形状视为主图（bento 页型只有一张主图 + 若干辅图）。
    页内没有图片则跳过——不是所有页都是 bento。
    """
    out = []
    page_w = prs.slide_width
    for idx, slide in enumerate(prs.slides, 1):
        pics = [sh for sh, ing in _iter_shapes(slide.shapes) if not ing and _is_picture(sh)]
        if not pics:
            continue
        main = max(pics, key=lambda s: s.width or 0)
        ratio = main.width / page_w
        diff = abs(ratio - G9_TARGET)
        verdict = "PASS" if diff <= G9_TOL else "FAIL"
        out.append({
            "check": "G9", "page": idx, "shape": main.name, "verdict": verdict,
            "ratio": round(ratio, 4), "target": G9_TARGET, "tol": G9_TOL,
            "msg": f"主图宽/页宽 = {ratio:.4f}，目标 {G9_TARGET}±{G9_TOL}",
        })
    return out


def check_g10(prs) -> list[dict]:
    """G10 图片不裁：图片形状纵横比 = 源图纵横比，相对差 ≤0.5%。

    源图纵横比从 image blob 读（PIL 不一定在，退到 pptx 的 image.size）。
    """
    out = []
    for idx, slide in enumerate(prs.slides, 1):
        for sh, in_group in _iter_shapes(slide.shapes):
            if in_group or not _is_picture(sh):
                continue
            w_px = _emu_to_px(sh.width)
            h_px = _emu_to_px(sh.height)
            if not w_px or not h_px:
                continue
            try:
                src_w, src_h = sh.image.size
            except Exception:
                out.append({
                    "check": "G10", "page": idx, "shape": sh.name, "verdict": "SKIP",
                    "msg": "读不到源图尺寸，跳过（记未验）",
                })
                continue
            if not src_h:
                continue
            shape_ar = w_px / h_px
            src_ar = src_w / src_h
            rel = abs(shape_ar - src_ar) / src_ar
            verdict = "PASS" if rel <= G10_TOL else "FAIL"
            out.append({
                "check": "G10", "page": idx, "shape": sh.name, "verdict": verdict,
                "shape_ar": round(shape_ar, 5), "src_ar": round(src_ar, 5),
                "rel_diff": round(rel, 5), "tol": G10_TOL,
                "msg": f"形状 {shape_ar:.4f} vs 源图 {src_ar:.4f}，相对差 {rel*100:.3f}%",
            })
    return out


# ── 声明覆盖 ────────────────────────────────────────────────────────────────

def parse_declarations(text: str) -> tuple[list[dict], list[str]]:
    """从声明表里解析行。返回 (合法行, 问题列表)。

    接受 Markdown 表格行：| 出口 | 对象 | 丢失项 | 原因 | 替代物 | 版本 |
    表头必须含 DECL_FIELDS 全部六字段。
    """
    problems = []
    rows = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("|")]
    if not lines:
        return rows, ["声明表为空：没有任何 Markdown 表格行"]

    header_idx = None
    for i, ln in enumerate(lines):
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if all(f in cells for f in DECL_FIELDS):
            header_idx = i
            cols = {f: cells.index(f) for f in DECL_FIELDS}
            break
    if header_idx is None:
        return rows, [f"声明表缺表头：需要同时含 {'/'.join(DECL_FIELDS)} 六列"]

    for ln in lines[header_idx + 1:]:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue  # 分隔行
        if len(cells) < len(DECL_FIELDS):
            problems.append(f"声明行列数不足：{ln[:60]}")
            continue
        row = {f: cells[cols[f]] for f in DECL_FIELDS}
        empty = [f for f in DECL_FIELDS if not row[f]]
        if empty:
            problems.append(f"声明行缺字段 {empty}：{row.get('对象', '?')}")
            continue
        rows.append(row)
    return rows, problems


def check_declarations(decl_path: Path | None) -> tuple[list[dict], list[str], list[dict]]:
    """返回 (判据项, 问题, 已声明行)。"""
    items = []
    problems = []
    rows = []
    if decl_path is None:
        items.append({
            "check": "DECL", "page": 0, "shape": "-", "verdict": "WARN",
            "msg": "未给 --declarations，声明覆盖未验（按未验记账）",
        })
        return items, problems, rows
    if not decl_path.exists():
        problems.append(f"声明文件不存在：{decl_path}")
        return items, problems, rows

    rows, probs = parse_declarations(decl_path.read_text(encoding="utf-8"))
    problems.extend(probs)
    # 对象列写的是「G4 弧形分割」这种带名称的形式，按 G 编号前缀匹配
    declared_ids = set()
    for r in rows:
        head = r["对象"].strip().split()[0] if r["对象"].strip() else ""
        if head:
            declared_ids.add(head)

    for obj in DECLARABLE:
        if obj in declared_ids:
            items.append({
                "check": "DECL", "page": 0, "shape": obj, "verdict": "PASS",
                "msg": f"{obj} 已声明降级",
            })
        else:
            items.append({
                "check": "DECL", "page": 0, "shape": obj, "verdict": "FAIL",
                "msg": f"{obj} 属「不做」档但没有声明行（该有声明却没有）",
            })
    return items, problems, rows


# ── 主流程 ──────────────────────────────────────────────────────────────────


def _exit2(code: str, msg: str, as_json: bool = False) -> int:
    """2 出口：code 是子码 2a（环境）/ 2b（输入）。退出码统一 2，子码进 stderr 与 JSON。"""
    print(f"{code} 没跑成：{msg}", file=sys.stderr)
    if as_json:
        print(json.dumps({"ok": False, "exit": 2, "subcode": code, "error": msg},
                         ensure_ascii=False))
    return 2


def main() -> int:
    ap = argparse.ArgumentParser(
        description="几何三出口对账闸（P0：G1c / G9 / G10 + 声明覆盖）",
        epilog="退出码：0 无 FAIL / 1 有 FAIL / 2a 环境错 / 2b 输入错",
    )
    ap.add_argument("pptx", help="C 出口产物（.pptx）")
    ap.add_argument("--declarations", help="降级声明表（Markdown，含六字段表头）")
    ap.add_argument("--css-radius", type=float, default=18.0,
                    help="源 deck 的 --radius（CSS px），默认 18（assets/base.css:62）")
    ap.add_argument("--json", action="store_true", help="末行输出机器可读摘要")
    a = ap.parse_args()

    # 环境错 → 2a
    try:
        from pptx import Presentation
    except Exception as e:
        return _exit2("2a", f"缺 python-pptx（{e}）", a.json)

    src = Path(a.pptx)
    if not src.exists():
        return _exit2("2b", f"文件不存在 {src}", a.json)
    try:
        prs = Presentation(str(src))
    except Exception as e:
        return _exit2("2a", f"读不开 {src}（{e}）", a.json)

    # 输入错 → 2b：画布与声明坐标系对不上
    expect_w = CANVAS_W * EMU_PER_PX
    if abs(prs.slide_width - expect_w) > EMU_PER_PX:
        return _exit2(
            "2b",
            f"画布宽 {prs.slide_width} EMU ≠ 期望 {int(expect_w)}"
            f"（{CANVAS_W}px @ {PX_PER_IN}px/in）。两件不同册或版本不匹配。",
            a.json,
        )

    rep = {
        "g1c": check_g1c(prs, a.css_radius),
        "g9": check_g9(prs),
        "g10": check_g10(prs),
    }
    decl_items, decl_problems, decl_rows = check_declarations(
        Path(a.declarations) if a.declarations else None
    )

    all_items = [i for v in rep.values() for i in v] + decl_items
    fails = [i for i in all_items if i["verdict"] == "FAIL"]
    passes = [i for i in all_items if i["verdict"] == "PASS"]
    skips = [i for i in all_items if i["verdict"] == "SKIP"]
    warns = [i for i in all_items if i["verdict"] == "WARN"]

    # 零条目即失败（2026-11-25 加）：三条硬判据必须各自真的判过东西。
    # 事故：样张里全是 RECTANGLE/OVAL，没有 roundRect、没有图片 ⇒ G1c/G9/G10 的循环体
    # 一次都没进，产出 0 条。而汇总判据是 `ok = not fails and not decl_problems`——
    # 零条目也算过。于是「判据没跑」与「判据跑了全过」在输出上完全一样：
    # 都是 PASS 7 · FAIL 0 退 0。
    # ⛔ 这不是「拒绝被读成同意」，是「没跑被读成通过」——比前者更狠。
    # 判据：这条判据必须至少产出一条（PASS/FAIL/SKIP 都算跑了）。
    # ⛔ 只认 PASS/SKIP 是错的：FAIL 恰恰证明它跑了并发现了问题，那更该报出来。
    # 「零条目」＝空列表＝它什么都没说。
    REQUIRED_CHECKS = ("g1c", "g9", "g10")
    empty_checks = [name for name in REQUIRED_CHECKS if not rep.get(name)]

    for it in all_items:
        print(f"{it['verdict']:<4} [{it['check']}] p{it['page']} {it['shape']} — {it['msg']}")
    for p in decl_problems:
        print(f"FAIL [DECL] — {p}")
    for name in empty_checks:
        print(f"FAIL [EMPTY] — {name.upper()} 零条目：这条判据一次都没跑"
              f"（样张里没有它认的对象，或取对象那段坏了）。⛔ 零条目不算通过。")

    ok = not fails and not decl_problems and not empty_checks
    print(
        f"\n{'✓' if ok else '✗'} 几何对账：{len(prs.slides)} 页 · "
        f"PASS {len(passes)} · FAIL {len(fails)} · SKIP {len(skips)} · WARN {len(warns)}"
    )
    # 各判据条目数单独报一行：人一眼看出哪条是空的，⛔ 不用去数上面的明细。
    print("条目数：" + " · ".join(
        f"{name.upper()} {len(rep.get(name, []))}" for name in REQUIRED_CHECKS
    ) + (f" · EMPTY {','.join(n.upper() for n in empty_checks)}" if empty_checks else ""))
    if a.json:
        print(json.dumps({
            "ok": ok,
            "pages": len(prs.slides),
            "pass": len(passes),
            "fail": len(fails),
            "skip": len(skips),
            "warn": len(warns),
            "decl_rows": len(decl_rows),
            "decl_problems": decl_problems,
            "empty_checks": empty_checks,
            "per_check": {name: len(rep.get(name, [])) for name in REQUIRED_CHECKS},
            "canvas": {"css": [CSS_CANVAS_W, CSS_CANVAS_H], "ppt": [CANVAS_W, CANVAS_H],
                       "css_to_ppt": round(CSS_TO_PPT, 6)},
        }, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
