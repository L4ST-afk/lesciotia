#!/usr/bin/env python3
"""C 出口 · 可改件体检（H1–H8）。

判据见 references/pptx-hygiene.md。只读不排版：几何、字号、字体、粗斜体一律不自动改。
退出码：0 无 FAIL / 1 有 FAIL / 2 没跑成（缺依赖、读不开、整页贴图件不适用）。
"""
from __future__ import annotations

import argparse
import json
import sys

EMU_PT = 12700.0
EFFECT_TAGS = {"outerShdw", "innerShdw", "glow", "reflection", "softEdge", "sp3d", "scene3d"}


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _iter_effect_lists(node):
    """产出 (作用域, 元素)：作用域是 spPr 或 rPr。"""
    for el in node.iter():
        if _local(el.tag) != "effectLst":
            continue
        parent = el.getparent()
        scope = _local(parent.tag) if parent is not None else "?"
        if scope in ("spPr", "rPr"):
            yield scope, el


def _effect_tags(effect_el):
    return sorted({_local(c.tag) for c in effect_el} & EFFECT_TAGS)


def _pt(v):
    return None if v is None else round(v / EMU_PT, 2)


def _iter_shapes(shapes, in_group=False):
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for sh in shapes:
        yield sh, in_group
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _iter_shapes(sh.shapes, True)


def _is_bitmap_deck(prs):
    """整页一张图 = A 出口贴图件，本卷不适用。"""
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    slides = list(prs.slides)
    if not slides:
        return False
    sw, sh_ = prs.slide_width, prs.slide_height
    area = float(sw) * float(sh_)
    for s in slides:
        shapes = list(s.shapes)
        if len(shapes) != 1:
            return False
        sh = shapes[0]
        if sh.shape_type != MSO_SHAPE_TYPE.PICTURE:
            return False
        try:
            a = float(sh.width) * float(sh.height)
        except TypeError:
            return False
        if a / area < 0.90:
            return False
    return True


def inspect(path, bleed_pt=12.0, sizes=None, fonts=None):
    from pptx import Presentation

    prs = Presentation(path)
    sw, sh_ = prs.slide_width, prs.slide_height
    bleed = bleed_pt * EMU_PT

    fail, warn, info = [], [], []
    size_hist = {}
    font_hist = {}

    for idx, slide in enumerate(prs.slides, 1):
        if str(slide.element.get("show", "1")) == "0":
            warn.append({"page": idx, "check": "H3", "msg": "隐藏页"})
        for shp, in_group in _iter_shapes(slide.shapes):
            name = getattr(shp, "name", "?")
            sid = getattr(shp, "shape_id", "?")

            # H1 形状级装饰
            for scope, el in _iter_effect_lists(shp._element):
                if scope != "spPr":
                    continue
                tags = _effect_tags(el)
                if tags:
                    fail.append({"page": idx, "check": "H1", "shape": name, "id": sid,
                                 "msg": "形状装饰残留：" + "/".join(tags)})

            # H2 文本级装饰
            if getattr(shp, "has_text_frame", False):
                for p_i, para in enumerate(shp.text_frame.paragraphs, 1):
                    for r_i, run in enumerate(para.runs, 1):
                        for scope, el in _iter_effect_lists(run._r):
                            if scope != "rPr":
                                continue
                            tags = _effect_tags(el)
                            if tags:
                                fail.append({"page": idx, "check": "H2",
                                             "shape": f"{name} p{p_i} r{r_i}",
                                             "id": sid, "msg": "文字装饰残留：" + "/".join(tags)})

                        # H5 字号 / H6 字体 / H8 粗斜体
                        fname = run.font.name
                        if fname:
                            font_hist.setdefault(fname, []).append(f"{idx}:{name}")
                        if run.font.size is not None:
                            pt = round(run.font.size.pt, 1)
                            size_hist.setdefault(pt, []).append(f"{idx}:{name}")
                        if run.font.bold or run.font.italic:
                            warn.append({"page": idx, "check": "H8", "shape": name,
                                         "msg": f"粗/斜体：b={run.font.bold} i={run.font.italic}"})

                # H4 空文本框（只判真文本框；装饰性自选图形没有字是正常）
                from pptx.enum.shapes import MSO_SHAPE_TYPE as _ST
                if shp.shape_type == _ST.TEXT_BOX and not shp.text_frame.text.strip():
                    fail.append({"page": idx, "check": "H4", "shape": name, "id": sid,
                                 "msg": "空文本框"})

                # H7 段落残留
                for p_i, para in enumerate(shp.text_frame.paragraphs, 1):
                    sb = para.space_before.pt if para.space_before is not None else None
                    sa = para.space_after.pt if para.space_after is not None else None
                    if (sb and sb > 0) or (sa and sa > 0):
                        warn.append({"page": idx, "check": "H7", "shape": f"{name} p{p_i}",
                                     "msg": f"段前后残留 sb={sb} sa={sa}"})
                    pPr = para._p.find("{http://schemas.openxmlformats.org/drawingml/2006/main}pPr")
                    if pPr is not None:
                        marL = int(pPr.get("marL") or 0)
                        indent = int(pPr.get("indent") or 0)
                        has_bullet = any(_local(c.tag) in ("buChar", "buAutoNum", "buBlip")
                                         for c in pPr)
                        if (marL or indent) and not has_bullet:
                            warn.append({"page": idx, "check": "H7", "shape": f"{name} p{p_i}",
                                         "msg": f"缩进残留 marL={_pt(marL)}pt indent={_pt(indent)}pt"})

            # H3 越界与零尺寸（组内坐标未换算，只判零尺寸）
            if not in_group:
                try:
                    l, t = _pt(shp.left), _pt(shp.top)
                    w, h = _pt(shp.width), _pt(shp.height)
                except TypeError:
                    l = t = w = h = None
                if w is not None and h is not None and (w <= 0 or h <= 0):
                    fail.append({"page": idx, "check": "H3", "shape": name, "id": sid,
                                 "msg": f"零尺寸：{w}×{h}pt"})
                if None not in (l, t, w, h):
                    ob = bleed / EMU_PT
                    sw_pt, sh_pt = _pt(sw), _pt(sh_)
                    fully_out = (l + w <= 0 or t + h <= 0 or l >= sw_pt or t >= sh_pt)
                    partial = (l < -ob or t < -ob or l + w > sw_pt + ob or t + h > sh_pt + ob)
                    if fully_out:
                        fail.append({"page": idx, "check": "H3", "shape": name, "id": sid,
                                     "msg": f"整块在画布外：({l},{t}) {w}×{h}pt"})
                    elif partial:
                        warn.append({"page": idx, "check": "H3", "shape": name, "id": sid,
                                     "msg": f"越界疑似误拖：({l},{t}) {w}×{h}pt —— 出血则豁免"})

    # H5/H6 汇总
    if sizes:
        allowed = [float(x) for x in sizes.split(",") if x.strip()]
        for pt, refs in size_hist.items():
            if pt not in allowed:
                warn.append({"page": 0, "check": "H5", "shape": "-",
                             "msg": f"字号 {pt}pt 不在允许档（{refs[0]} 起 {len(refs)} 处）"})
    if fonts:
        allowed_f = [x.strip() for x in fonts.split(",") if x.strip()]
        for f, refs in font_hist.items():
            if f not in allowed_f:
                warn.append({"page": 0, "check": "H6", "shape": "-",
                             "msg": f"字体「{f}」不在白名单（{len(refs)} 处）"})

    info.append({"check": "H5", "msg": "字号直方图：" + ", ".join(f"{k}pt×{len(v)}" for k, v in sorted(size_hist.items()))})
    info.append({"check": "H6", "msg": "字体清单：" + ", ".join(f"{k}×{len(v)}" for k, v in sorted(font_hist.items()))})

    return {"pages": len(prs.slides), "fail": fail, "warn": warn, "info": info}


def apply_fix(path, out, bleed_pt):
    """只删 effectLst、只把段前后与缩进归零。"""
    from pptx import Presentation
    from pptx.util import Pt

    prs = Presentation(path)
    removed = 0
    for slide in prs.slides:
        for shp, _ in _iter_shapes(slide.shapes):
            el = shp._element
            for scope, eff in _iter_effect_lists(el):
                if scope == "spPr":
                    eff.getparent().remove(eff)
                    removed += 1
            if getattr(shp, "has_text_frame", False):
                for para in shp.text_frame.paragraphs:
                    for run in para.runs:
                        for scope, eff in _iter_effect_lists(run._r):
                            if scope == "rPr":
                                eff.getparent().remove(eff)
                                removed += 1
                    if para.space_before and para.space_before.pt > 0:
                        para.space_before = Pt(0)
                    if para.space_after and para.space_after.pt > 0:
                        para.space_after = Pt(0)
    prs.save(out)
    return removed


def main():
    ap = argparse.ArgumentParser(description="C 出口可改件体检（H1–H8）")
    ap.add_argument("pptx")
    ap.add_argument("--bleed", type=float, default=12.0, help="允许出血量（pt），默认 12")
    ap.add_argument("--sizes", help="允许字号档，如 18,24,32,48")
    ap.add_argument("--fonts", help="允许字体白名单，逗号分隔")
    ap.add_argument("--strict", action="store_true", help="WARN 也按红算")
    ap.add_argument("--fix", action="store_true", help="删 effectLst、清零段前后与缩进")
    ap.add_argument("-o", "--out", help="--fix 的输出文件（缺省拒绝原地写）")
    ap.add_argument("--json", action="store_true", help="末行输出机器可读摘要")
    a = ap.parse_args()

    try:
        from pptx import Presentation  # noqa: F401
    except Exception as e:  # 缺依赖按「没跑成」处理
        print(f"缺 python-pptx：{e}", file=sys.stderr)
        return 2

    try:
        prs_check = Presentation(a.pptx)
    except Exception as e:
        print(f"读不开 {a.pptx}：{e}", file=sys.stderr)
        return 2

    if _is_bitmap_deck(prs_check):
        print("不适用：这像 A 出口的整页贴图件（每页仅一张满版图），本卷判据不成立。", file=sys.stderr)
        return 2

    rep = inspect(a.pptx, a.bleed, a.sizes, a.fonts)
    if a.fix and a.out:
        try:
            removed = apply_fix(a.pptx, a.out, a.bleed)
            print(f"已写 {a.out}（删 effectLst {removed} 处；几何/字号/字体未动）")
            rep = inspect(a.out, a.bleed, a.sizes, a.fonts)
        except Exception as e:
            print(f"写不出 {a.out}：{e}", file=sys.stderr)
            return 2
    fails = len(rep["fail"])
    warns = len(rep["warn"])

    for item in rep["fail"]:
        print(f"FAIL [{item['check']}] p{item['page']} {item.get('shape','')} — {item['msg']}")
    for item in rep["warn"]:
        print(f"WARN [{item['check']}] p{item['page']} {item.get('shape','')} — {item['msg']}")
    for item in rep["info"]:
        print(f"INFO [{item['check']}] {item['msg']}")

    if a.fix and not a.out:
        print("--fix 需要 -o 指定新文件，拒绝原地改", file=sys.stderr)
        return 2

    ok = (fails == 0) and (not a.strict or warns == 0)
    print(f"\n{'✓' if ok else '✗'} 体检：{rep['pages']} 页 · FAIL {fails} · WARN {warns}"
          f"{'（strict）' if a.strict else ''}")
    if a.json:
        print(json.dumps({"ok": ok, "pages": rep["pages"], "fail": fails, "warn": warns,
                          "fixed": a.fix and bool(a.out)}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
