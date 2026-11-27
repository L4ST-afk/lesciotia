#!/usr/bin/env python3
"""生成 assets/metrics.json —— 来雪亭三出口（B 预览 / C pptx / 回解）共用的断行真值源。

为什么要这个脚本（2026-11-26，吸纳 ppt-studio 清单 P0-1）：
  换算常量以前散在三处手抄：export-pptx.py 的 `PX_PER_IN = 120.0`、
  pptx-to-html.py 的同名常量、wash_bridge.py 的 `120`；字宽又是两个更隐蔽的
  魔数（拉丁 0.55、等宽 0.6 em）。改一处漏两处，断行就会「这版看着对、那版差半字」。
  真值只留一份：本脚本用 fontTools 读随包字体的真实 advance，写出 metrics.json，
  其余脚本一律读它，⛔ 不许再手抄。

口径（三条，别自己加解释）：
  1. `adv_cjk` 是**中文一个字的宽度（em 倍数）**，取所有含汉字字体实测值的中位数。
     实测中位数恰好 1.0——与 B 侧旧常量一致，所以这版换源不改版式行为。
  2. `adv_latin_ratio` / `adv_mono_ratio` 是「按字符数估宽」时拉丁与等宽的均值倍数。
     旧值 0.55 / 0.6 是粗估；这里改成实测中位数（0.556 / 0.6）。
     ⚠️ 与旧值差 1%：nav 条这类「按字数排位置」的元素会挪半点，属预期，不是回归。
  3. `line_height_em` 1.2（字体默认行高）+ `line_spacing` 1.15（PPT 段距）是 C 侧
     算代码页行高的两个乘数，同样不许在脚本里再抄一次。

幂等：产物不含时间戳、键序固定（sort_keys）、浮点统一 round(6)。
连跑两次二进制一致 —— selftest 有一条专门对账这个。

用法：
  python3 scripts/measure-metrics.py            # 写 assets/metrics.json
  python3 scripts/measure-metrics.py --check    # 只比对不写；与现有文件不一致则 exit 1
  python3 scripts/measure-metrics.py --json     # 打到 stdout，不写文件

退出码：0 成功/一致；1 缺 fontTools 或 --check 不一致。
"""
import argparse
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
OUT = os.path.join(SKILL, "assets", "metrics.json")
FONT_DIR = os.path.join(SKILL, "assets", "fonts")

# 画布坐标系：1600×900 px = 13.333×7.5 in（PPT 默认 16:9）。1 in = 120 px 是全库唯一刻度。
CANVAS_W, CANVAS_H = 1600, 900
PX_PER_IN = 120.0
EMU_PER_IN = 914400
# 行高两个乘数：字体默认行高 ~1.2 em，C 侧 line_spacing 用 1.15（代码页实算过，改了就顶出面板）。
LINE_HEIGHT_EM = 1.2
LINE_SPACING = 1.15

# 量字宽用的探针：汉字取「中」，拉丁取 a–z 均值，等宽取数字 0。
CJK_PROBE = "中"
LATIN_PROBE = "abcdefghijklmnopqrstuvwxyz"
MONO_PROBE = "0"

README = (
    "断行真值源：B 预览模板 / C pptx 导出 / 回解三条出口共读这一份。"
    "由 scripts/measure-metrics.py 用 fontTools 读随包字体实测生成；"
    "手改任一数值都会被 check-fonts.py 的 F9 判红（重新实测对不上）。"
    "改字体、改刻度时重跑生成脚本，不要编辑本文件。"
    "拉丁子集（Inter/Playfair 的 157 字形子集）不含 a–z，adv_latin_avg 记 null 是子集口径，不是缺测。"
)


def _ttfont(path):
    from fontTools.ttLib import TTFont
    return TTFont(path)


def measure_font(path):
    """量一款字体：族名、upem、汉字/拉丁/数字的 advance（em 倍数）。"""
    font = _ttfont(path)
    cmap = font.getBestCmap() or {}
    hmtx = font["hmtx"]
    upem = float(font["head"].unitsPerEm)

    def adv(ch):
        name = cmap.get(ord(ch))
        if not name or name not in hmtx.metrics:
            return None
        return hmtx.metrics[name][0] / upem

    family = None
    for nid in (16, 1):  # 16 = typographic family，缺失才退 1
        try:
            family = font["name"].getDebugName(nid)
        except Exception:
            family = None
        if family:
            break

    latin = [adv(c) for c in LATIN_PROBE if adv(c) is not None]
    return {
        "file": os.path.relpath(path, SKILL).replace(os.sep, "/"),
        "family": family or os.path.splitext(os.path.basename(path))[0],
        "upem": int(upem),
        "adv_cjk": None if adv(CJK_PROBE) is None else round(adv(CJK_PROBE), 6),
        "adv_latin_avg": round(statistics.fmean(latin), 6) if latin else None,
        "adv_digit": None if adv(MONO_PROBE) is None else round(adv(MONO_PROBE), 6),
        "glyphs": len(cmap),
    }


def collect():
    files = []
    for ext in ("**/*.ttf", "**/*.otf", "**/*.woff2"):
        files.extend(glob.glob(os.path.join(FONT_DIR, ext), recursive=True))
    rows = build_rows(sorted(set(files)))
    return rows


def build_rows(files):
    rows = []
    for p in files:
        try:
            rows.append(measure_font(p))
        except Exception as e:  # 坏字体不该让整批量不出来，但必须点名
            print("! 量不出 %s：%s: %s" % (os.path.relpath(p, SKILL),
                                          type(e).__name__, e), file=sys.stderr)
    return rows


def build_metrics(rows):
    cjk = [r["adv_cjk"] for r in rows if r["adv_cjk"] is not None]
    latin = [r["adv_latin_avg"] for r in rows if r["adv_latin_avg"] is not None]
    mono = [r["adv_digit"] for r in rows if r["adv_digit"] is not None]
    # 族名重复（同一族 Regular/Bold 两个文件）时留第一条，另有 files 列表记全，
    # 免得后写的把先写的覆盖掉、闸门对账时找不到文件。
    fonts, dups = {}, {}
    for r in rows:
        fam = r["family"]
        if fam in fonts:
            dups.setdefault(fam, [fonts[fam]["file"]]).append(r["file"])
            continue
        fonts[fam] = {k: r[k] for k in ("file", "upem", "adv_cjk", "adv_latin_avg", "adv_digit")}
    for fam, extra in dups.items():
        fonts[fam]["files"] = extra

    def median(vals, fallback):
        return round(statistics.median(vals), 6) if vals else fallback

    return {
        "_readme": README,
        "version": 1,
        "canvas": {"w": CANVAS_W, "h": CANVAS_H},
        "PX_PER_IN": PX_PER_IN,
        "EMU_PER_IN": EMU_PER_IN,
        "adv_cjk": median(cjk, 1.0),
        "adv_latin_ratio": median(latin, 0.55),
        "adv_mono_ratio": median(mono, 0.6),
        "line_height_em": LINE_HEIGHT_EM,
        "line_spacing": LINE_SPACING,
        "probe": {"cjk": CJK_PROBE, "latin": LATIN_PROBE, "mono": MONO_PROBE},
        "fonts": fonts,
    }


def render(metrics):
    return json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main():
    ap = argparse.ArgumentParser(description="生成 assets/metrics.json（断行真值源）")
    ap.add_argument("--check", action="store_true", help="只比对现有文件，不一致则 exit 1")
    ap.add_argument("--json", action="store_true", help="打到 stdout，不写文件")
    args = ap.parse_args()

    try:
        import fontTools  # noqa: F401
    except ImportError:
        print("FAIL 缺 fontTools：pip install fonttools（量不出真字宽就别造数）", file=sys.stderr)
        return 1

    text = render(build_metrics(collect()))

    if args.json:
        sys.stdout.write(text)
        return 0

    if args.check:
        if not os.path.isfile(OUT):
            print("FAIL 缺 assets/metrics.json：先跑 scripts/measure-metrics.py", file=sys.stderr)
            return 1
        with open(OUT, encoding="utf-8") as fh:
            old = fh.read()
        if old != text:
            print("FAIL assets/metrics.json 与实测不一致：重跑 scripts/measure-metrics.py",
                  file=sys.stderr)
            return 1
        print("PASS metrics.json 与字体实测一致")
        return 0

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)
    m = json.loads(text)
    print("写 %s" % os.path.relpath(OUT, SKILL))
    print("  PX_PER_IN=%s adv_cjk=%s latin=%s mono=%s fonts=%d"
          % (m["PX_PER_IN"], m["adv_cjk"], m["adv_latin_ratio"],
             m["adv_mono_ratio"], len(m["fonts"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
