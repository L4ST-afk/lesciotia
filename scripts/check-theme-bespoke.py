#!/usr/bin/env python3
"""瓦作表态闸：一个主题是「换皮」还是「换工艺」，逐族称一称。

## 为什么要有这一支

2026-12-01 立。十一件瓦作把「配色 + 材质 token」做得很好，但把组件摊开看就露了：
导航条、表格、引语三族，十一个主题里**没有一家**动过形状——它们至今是 `layouts.css`
的默认款。计量条是唯一被逐家重画的一族，于是它一改，全库立刻有了十一种脾气。

判据由此反推：**主题的价值不在 `:root` 有多少 token，而在「组件被它的材料改造过」**。
只写 token、不写组件的主题，换主题时读者除了颜色变化，摸不到任何工艺差别。

## 怎么判（三档，别混）

- `MISS`（缺口，WARN）：这一族在该主题里一条形态声明都没有 —— 它还在用默认款。
- `SKIN`（疑似换皮，WARN）：有规则，但只改了颜色/不透明度，形状与材料没动。
- `FAIL`：**相对基线退化** —— 基线里有、现在没了。人可以慢慢补，但不许越补越少。

⛔ 这不是「九族必须齐全才算交付」的硬闸：现状就是 6/9（导航、表、引语三族全缺），
一次性逼齐只会催生「为过关而写的空规则」。它是一把尺 + 一道棘轮：量出缺口，锁住退步。

## 棘轮怎么用

    python3 scripts/check-theme-bespoke.py --write-baseline   # 只在「确实补完了」之后才写
    python3 scripts/check-theme-bespoke.py                    # 日常：读基线，退一步就红

⛔ 不许为了让闸门变绿去写 `--write-baseline`：那等于把缺口写进合同。
基线只该在**新增一族表态完成**之后更新，并且同一提交里带上组件的实际改动。

## 用法

    python3 scripts/check-theme-bespoke.py [themes_dir]
        --baseline PATH     基线文件（默认 assets/themes/.bespoke-baseline.json）
        --write-baseline    用当前实测覆盖基线（见上，慎用）
        --only SLUG         只量一件
        --md OUT.md         人读矩阵
        --json OUT.json     机器可读明细
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
THEMES = os.path.join(ROOT, "assets", "themes")
BASELINE = os.path.join(THEMES, ".bespoke-baseline.json")

# 九族：族名 → （选择器判据, 这一族「表态」要动什么, ⛔ 不许什么）
# 判据只认**组件类名**，不认 token：一条 `--bar-track` 是材料，一条 `.bars .track{}` 才是组件。
FAMILIES = {
    "按钮": (r"\.(pill|btn|cta|ghost)\b",
             "边角、描边、压印或高光——按本作材料定（石/纸/玻璃/金属/屏）",
             "⛔ 只换填充色就交差"),
    # 只认导航本体：`.deck-header` 是页面抬头（字号与字距），别混进来充数——
    # 混进来会让「导航族有 2 条」成为假信号（2026-12-01 实测踩过）。
    "导航": (r"\.(deck-nav|nav\b|nav-[a-z]+|sec-[a-z]+)",
             "条高、分隔节奏、当前节的标记形态（实块/圆点/描边/缺口）",
             "⛔ 十一件共用同一副默认导航条"),
    "标签": (r"\.(tag|chip|kicker|img-tag)\b",
              "形状（贴纸/印章/牌匾/票据）、字距、压边或缺口",
              "⛔ 一律做成同款圆角药丸"),
    "卡":   (r"\.(card|g-card|fig|img-frame|panel|cell|tile)\b",
              "边角、投影是硬是软、卡面材质、顶线与角标",
              "⛔ 只把底色加深一档"),
    "计量": (r"(--bar-|\.bars\b|\.progress-bar|\.track\b)",
              "轨道与条身的读数语言（刻度/分段/水位/排线/网目⋯）",
              "⛔ 又回到「一条渐变 + 一个圆角」"),
    "表":   (r"(\btable\b|\.table\b|\.gantt|\.params\b|\.cmp\b|\.term\b)",
              "格线粗细与颜色、表头是纸是牌、行高与斑马纹有无",
              "⛔ 表格永远是 `layouts.css` 那副默认格线"),
    "引语": (r"\.(quote|lede|claim|pull)\b",
              "引号/竖线/缩进/字号差的组合，按本作的语言定",
              "⛔ 只把字放大一号就当引语"),
    "分隔页码": (r"\.(rule|divider|slide-number|pager|footer|page-no)\b",
                  "线的粗细与断法、页码是钤印还是打孔还是 OSD",
                  "⛔ 一条 1px 灰线通吃全库"),
    "材质样片": (r"\.(mats\b|mat-[a-z]|sample|swatch)|\.(cp|yx|gh|qj|fz|pg|wf|fb)-",
                  "样片的形状与配色关系（圆盘/方片/条带）",
                  "⛔ 样片比主题本体还花"),
}

# 形态属性：改了这些才算「动了形」，只改 color/opacity 不算（那是换皮）。
FORM = re.compile(
    r"(border-radius|border(-top|-bottom|-left|-right)?\s*:|box-shadow|background-image|"
    r"background\s*:|letter-spacing|padding|margin|transform|clip-path|filter|"
    r"text-shadow|outline|background-size|background-position|font-family|"
    r"height|width|gap|grid-template|display|position|mix-blend-mode|mask)")


def families_in(text):
    """返回 {族名: 命中条数}；只数「选择器命中族 且 声明里有形态属性」的规则。"""
    body = re.sub(r"/\*[\s\S]*?\*/", "", text)
    rules = re.findall(r"([^{};]+)\{([^{}]*)\}", body)
    counts = {name: 0 for name in FAMILIES}
    for sel, dec in rules:
        if not dec.strip():
            continue
        formed = bool(FORM.search(dec))
        for name, (pat, _, _) in FAMILIES.items():
            if re.search(pat, sel) and formed:
                counts[name] += 1
    return counts


def skin_only(text, name):
    """该族有规则，但一条形态声明都没有 ⇒ 疑似换皮。返回 True/False。"""
    body = re.sub(r"/\*[\s\S]*?\*/", "", text)
    pat = FAMILIES[name][0]
    saw_rule = False
    for sel, dec in re.findall(r"([^{};]+)\{([^{}]*)\}", body):
        if re.search(pat, sel) and dec.strip():
            saw_rule = True
            if FORM.search(dec):
                return False
    return saw_rule


def measure(themes_dir, only=None):
    out = {}
    for fn in sorted(os.listdir(themes_dir)):
        if not fn.endswith(".css"):
            continue
        slug = fn[:-4]
        if only and slug != only:
            continue
        text = open(os.path.join(themes_dir, fn), encoding="utf-8").read()
        counts = families_in(text)
        out[slug] = {
            "counts": counts,
            "covered": sorted(k for k, v in counts.items() if v),
            "skinned": sorted(k for k, v in counts.items() if not v and skin_only(text, k)),
            "coverage": sum(1 for v in counts.values() if v),
        }
    return out


def main():
    ap = argparse.ArgumentParser(description="瓦作表态闸：逐族量「换皮还是换工艺」")
    ap.add_argument("themes_dir", nargs="?", default=THEMES)
    ap.add_argument("--baseline", default=BASELINE)
    ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()

    got = measure(a.themes_dir, a.only)
    if not got:
        print("没有主题 CSS 可量", file=sys.stderr)
        return 2

    if a.write_baseline:
        os.makedirs(os.path.dirname(a.baseline), exist_ok=True)
        payload = {k: v["counts"] for k, v in got.items()}
        with open(a.baseline, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")
        print(f"已写基线 {os.path.relpath(a.baseline, ROOT)}：{len(payload)} 件")
        return 0

    try:
        base = json.load(open(a.baseline, encoding="utf-8"))
    except FileNotFoundError:
        base = {}

    fails, warns = [], []
    for slug, v in sorted(got.items()):
        b = base.get(slug)
        for name, n in v["counts"].items():
            if n == 0:
                tag = "疑似换皮" if name in v["skinned"] else "缺口"
                warns.append(f"{slug}：{name}族{tag}（仍在用默认款）")
            if b is not None and n < b.get(name, 0):
                fails.append(f"{slug}：{name}族从 {b.get(name)} 条退到 {n} 条"
                             f" —— 补过的东西不许退回去")

    # 人读矩阵
    fams = list(FAMILIES)
    lines = ["| 瓦作 | " + " | ".join(fams) + " | 覆盖 |",
             "|---|" + "---|" * len(fams) + "---|"]
    for slug, v in sorted(got.items()):
        cells = []
        for f in fams:
            n = v["counts"][f]
            cells.append("—" if not n else str(n))
        lines.append(f"| `{slug}` | " + " | ".join(cells) + f" | {v['coverage']}/{len(fams)} |")
    table = "\n".join(lines)

    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write("# 瓦作表态矩阵（九族 × 主题）\n\n")
            f.write("数字＝该族「动了形态」的规则条数；`—` 表示这一族仍是默认款。\n")
            f.write("2026-12-01 三批（导航 → 表 → 引语）已把九族 11/11 补齐；此后新增瓦作按同一顺序补，缺口不算红、退化才红。\n\n")
            f.write(table + "\n\n")
            if warns:
                f.write("## 缺口\n\n" + "\n".join(f"- {w}" for w in warns) + "\n\n")
            if fails:
                f.write("## 退化\n\n" + "\n".join(f"- {x}" for x in fails) + "\n")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"themes": got, "fails": fails, "warns": warns},
                      f, ensure_ascii=False, indent=2)

    print(table)
    for w in warns:
        print(f"  ⚠ {w}")
    for x in fails:
        print(f"  ✗ {x}")
    if fails:
        print(f"FAIL 瓦作表态闸：{len(got)} 件，{len(fails)} 处退化、{len(warns)} 处缺口")
        return 1
    print(f"PASS 瓦作表态闸：{len(got)} 件、{len(warns)} 处缺口（缺口不算红，退化才算）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
