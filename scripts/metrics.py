#!/usr/bin/env python3
"""metrics.json 的唯一入口：换算刻度与字宽一律从这里拿，⛔ 别的脚本不许再抄常量。

为什么单独一层（2026-11-26，吸纳清单 P0-1）：
  直接 `json.loads(...)` 散在三个脚本里，等于把「读哪个文件、缺字段怎么办」
  复制三份 —— 换一次目录结构就要改三处，回到手抄的老毛病。这里只做三件事：
  定位文件、校验必备字段、把常用值摊平成模块常量。

缺文件时**硬失败**并给出生成命令：静默回落到 120/0.55 等于把真值源又变回魔数，
闸门从此查不出漂移（这是本卡最想避免的退化）。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
METRICS_PATH = os.path.join(SKILL, "assets", "metrics.json")

REQUIRED = ("PX_PER_IN", "adv_cjk", "adv_latin_ratio", "adv_mono_ratio",
            "line_height_em", "line_spacing")


def load(path=None):
    """读 metrics.json；缺文件或字段不全时抛 RuntimeError（带修法）。"""
    p = path or METRICS_PATH
    if not os.path.isfile(p):
        raise RuntimeError("缺 %s：先跑 python3 scripts/measure-metrics.py" % p)
    with open(p, encoding="utf-8") as fh:
        data = json.load(fh)
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        raise RuntimeError("%s 缺字段 %s：重跑 python3 scripts/measure-metrics.py"
                           % (os.path.basename(p), ", ".join(missing)))
    return data


M = load()
PX_PER_IN = float(M["PX_PER_IN"])
EMU_PER_IN = float(M.get("EMU_PER_IN", 914400))
ADV_CJK = float(M["adv_cjk"])            # 中文一个字 = ADV_CJK em
ADV_LATIN_RATIO = float(M["adv_latin_ratio"])
ADV_MONO_RATIO = float(M["adv_mono_ratio"])
LINE_HEIGHT_EM = float(M["line_height_em"])
LINE_SPACING = float(M["line_spacing"])
FONTS = M.get("fonts", {})


def adv_px(size_pt, chars=1):
    """字号（pt）→ 画布 px 的字宽：size/72 in * PX_PER_IN px/in。"""
    return size_pt / 72.0 * PX_PER_IN * chars


def text_width_px(t, size_pt, cjk=None, latin=None):
    """按「汉字 ADV_CJK、其余 ADV_LATIN_RATIO」估算一段文字的宽度（px）。

    ⚠️ 这是估宽不是量宽：真要锁断行还得拿字体文件实测（export-pptx 的 measure 段）。
    估算只用在「排位置、算面板宽」这类容得下误差的地方。
    """
    a = ADV_CJK if cjk is None else cjk
    b = ADV_LATIN_RATIO if latin is None else latin
    units = sum(a if ord(ch) > 127 else b for ch in t)
    return size_pt / 72.0 * PX_PER_IN * units


def font_metric(family, key="adv_cjk", default=None):
    """查某族的实测字宽；族名大小写与空白不敏感。查不到返回 default。"""
    norm = lambda s: "".join(c for c in str(s).lower() if c.isalnum())  # noqa: E731
    want = norm(family)
    for fam, rec in FONTS.items():
        if norm(fam) == want:
            return rec.get(key, default)
    return default
