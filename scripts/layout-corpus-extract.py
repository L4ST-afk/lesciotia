#!/usr/bin/env python3
"""从 ppt-studio 源码机械抽取「结构事实」，喂给 references/layout-corpus/eval-50.json。

⛔ 只取抽象结构：槽位数量与类型、图文槽位比、层级深度（用到的组件种类数）、结论带与否、
   页码与来源脚注与否、变体名。不取配色、字体、装饰、页眉页脚家族、文案、代码实现。
   本脚本是**取数工具**，不是闸门；闸门是 check-recipe-coverage.py（它不连网、不读源码）。

用法：
    python3 scripts/layout-corpus-extract.py --src /path/to/ppt-studio --out /tmp/facts-50.json
    python3 scripts/layout-corpus-extract.py --src … --out … --diff references/layout-corpus/eval-50.json
        --diff 只比对结构列（槽位数/图文比/结论带），不一致时列差异并以 exit 1 结束。
"""
import argparse
import ast
import json
import re
import sys
from pathlib import Path

# 每版式共有的开关参数，不算「内容槽位」
COMMON = {'deck', 'title', 'en', 'source', 'notes', 'section', 'num', 'variant',
          'subtitle', 'tag', 'info', 'style', 'current', 'index', 'lang'}

# 旋钮参数：调颜色/字号/列宽/对齐/叠压这类「怎么画」，不是「放什么」。算进槽位会把结构签名带偏
# （2026-11-26 首轮实测：`cols` 被当成表格槽位，agenda 被判成 image-split，26 处分歧里 11 处是这么来的）。
KNOBS = {'cols', 'col_widths', 'align', 'font_size', 'size', 'radius', 'frac', 'band_h', 'overlap',
         'card_style', 'conclusion_style', 'stmt_style', 'stmt_label', 'label_w', 'word_w',
         'cert_aspect', 'marker', 'icon', 'visual', 'arrows', 'colors', 'numbered', 'notes_row',
         'axis', 'side', 'top', 'bottom', 'placeholder', 'footer', 'links', 'side_left', 'side_right',
         'image_mode', 'watermark', 'title_size', 'body_size', 'image_h', 'highlight_col',
         'highlight_mode', 'highlight_rows', 'y_label', 'x_label', 'vs_text', 'topic_prefix',
         'impact_label', 'arrow_between', 'header_style', 'stmt', 'sub_periods'}

MEDIA_KEYS = {'image', 'images', 'photo', 'photos', 'figure', 'figures', 'img', 'src', 'picture',
              'image_grid', 'shots', 'tree', 'diagram'}
CHART_KEYS = {'chart', 'charts', 'series', 'plot'}
TABLE_KEYS = {'table', 'rows', 'columns', 'cols', 'header'}
NUM_KEYS = {'kpis', 'kpi', 'stat', 'stats', 'numbers', 'metric', 'metrics', 'outcomes'}
PROCESS_KEYS = {'steps', 'events', 'timeline', 'milestones', 'schedule', 'gantt'}
TEXT_KEYS = {'text', 'body', 'statement', 'conclusion', 'desc', 'lede', 'quote', 'caption',
             'summary', 'note', 'label', 'header', 'sub', 'points', 'items', 'bullets',
             'panels', 'cards', 'entries', 'problems', 'risks', 'innovations', 'achievements',
             'topics', 'need_cards', 'band_cards', 'references', 'profile', 'leader'}


def slot_type(name: str) -> str:
    n = name.lower()
    if n in MEDIA_KEYS or n.startswith('image') or n.endswith('_image'):
        return 'media'
    if n in CHART_KEYS:
        return 'chart'
    if n in TABLE_KEYS:
        return 'table'
    if n in NUM_KEYS:
        return 'kpi'
    if n in PROCESS_KEYS:
        return 'process'
    if n in TEXT_KEYS:
        return 'list' if n.endswith('s') and n not in ('text', 'body', 'summary', 'statement') else 'text'
    return 'list' if name.endswith('s') else 'text'


def parse(path: Path):
    src = path.read_text(encoding='utf-8', errors='ignore')
    tree = ast.parse(src)
    out = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        if not any(isinstance(d, ast.Name) and d.id == 'layout' for d in node.decorator_list):
            continue
        args = [a.arg for a in node.args.args]
        defaults = {}
        for a, d in zip(node.args.args[len(node.args.args) - len(node.args.defaults):],
                        node.args.defaults):
            try:
                defaults[a.arg] = ast.literal_eval(d)
            except Exception:
                defaults[a.arg] = None
        body_src = ast.get_source_segment(src, node) or ''
        calls = sorted(set(re.findall(r'\bA\.([a-z_]+)', body_src)))
        doc = (ast.get_docstring(node) or '').split('\n')[0].strip()
        slots = [a for a in args if a not in COMMON and a not in KNOBS and a != 'deck']
        out.append({
            'name': node.name,
            'module': path.name,
            'line': node.lineno,
            'args': args,
            'slots': [{'name': s, 'type': slot_type(s)} for s in slots],
            'n_slots': len(slots),
            'variants': defaults.get('variant'),
            'has_conclusion': ('conclusion' in args) or ('conclusion' in calls) or ('summary_band' in body_src),
            'has_number': ('num' in args) or ('num' in body_src) or ('page_no' in body_src),
            'has_source': ('source' in args),
            'components': calls,
            'depth': len(calls),
            'doc': doc,
        })
    return out


def counts(item):
    c = {'media': 0, 'chart': 0, 'table': 0, 'kpi': 0, 'process': 0, 'list': 0, 'text': 0}
    for s in item['slots']:
        c[s['type']] += 1
    return c


def media_ratio(item):
    c = counts(item)
    fig = c['media'] + c['chart'] + c['table']
    txt = c['list'] + c['text'] + c['kpi'] + c['process']
    if fig == 0 and txt == 0:
        return '—'
    return f'{fig}:{txt}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True, help='ppt-studio 仓库根目录')
    ap.add_argument('--out', required=True)
    ap.add_argument('--diff', help='与已入库的 eval-50.json 比对结构列')
    a = ap.parse_args()
    src = Path(a.src) / 'scripts' / 'pptstudio'
    if not src.is_dir():
        print(f'✗ 找不到 {src}：--src 应指向 ppt-studio 仓库根（内含 scripts/pptstudio/）', file=sys.stderr)
        return 2
    facts = {}
    for p in sorted(src.glob('*.py')):
        for it in parse(p):
            if it['name'] in facts:
                print(f'! 同名版式 {it["name"]}（{it["module"]}），后者覆盖前者', file=sys.stderr)
            facts[it['name']] = it
    for it in facts.values():
        it['media_ratio'] = media_ratio(it)
        it['counts'] = counts(it)
    Path(a.out).write_text(json.dumps({'source': 'bvb6417/ppt-studio', 'n': len(facts),
                                       'layouts': facts}, ensure_ascii=False, indent=1) + '\n',
                           encoding='utf-8')
    print(f'抽出 {len(facts)} 版式 → {a.out}')

    if a.diff:
        gold = json.loads(Path(a.diff).read_text(encoding='utf-8'))
        bad = 0
        for name, it in facts.items():
            g = (gold.get('layouts') or {}).get(name) if isinstance(gold.get('layouts'), dict) else None
            if g is None:
                g = next((x for x in gold.get('layouts') or [] if x.get('name') == name), None)
            if not g:
                print(f'✗ 金样本缺版式：{name}')
                bad += 1
                continue
            for k in ('n_slots', 'media_ratio', 'has_conclusion'):
                if g.get(k) != it[k]:
                    print(f'✗ {name}.{k}: 金样本 {g.get(k)!r} ≠ 实测 {it[k]!r}')
                    bad += 1
        print('diff 一致' if bad == 0 else f'diff 不一致 {bad} 处')
        return 0 if bad == 0 else 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
