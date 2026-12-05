#!/usr/bin/env python3
"""来雪亭·改件（restyle）：先出 plan，再落产物；只四类手术，⛔ 不碰内容。

为什么要这一层（2026-12-02，61201LO）：
  生成路线已经很多，改件（给现成 deck 做审美升级）却几乎无人做——因为「改」
  最容易顺手改掉内容。本脚本把「改」收成四类手术（delete／align／hierarchy／ratio），
  plan 先落盘、原件只读、产物另存，改完必须过内容对账与版面闸。

四类手术（schema 层只认这四个值，⛔ 其它一律拒收并指到具体条目）：
  delete     删冗余元素（重复标签、空盒、装饰线）——HTML 用 display:none，⛔ 不抽文本
  align      吸附栅格、统一基线、等距
  hierarchy  只改字号档与色阶，⛔ 不动字形与字体族
  ratio      图文占比、页边距、栏宽

三档强度（用户选一次）：
  light   只做 delete／align；⛔ 绝不并页、⛔ 不改页序
  medium  + hierarchy／ratio；允许并页，但每条并页必须写理由
  heavy   抽结构重排（页序可变），必须回读一轮

子命令：
  plan    --input deck.html|deck.pptx --intensity light|medium|heavy --out restyle-plan.json
  apply   --plan restyle-plan.json --out deck-restyled.html
  parity  --before 原模型.json --after 产物模型.json    （或 --before-file/--after-file 自动取数）
  verify  --plan … --product … [--fit]                  （回读＋对账＋版面闸）
  rollback --plan … [--product …] [--purge]             （核原件未动；--purge 删产物）

退出码：0 成功；1 判红（对账漂移／闸不过）；2 参数或 schema 错（含⛔ 无 plan 直接改）；
        3 环境类（Chrome 取不到数）；75 模拟中断（--interrupt-after）。
"""
import argparse
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import importlib.util


def _load_lh():
    spec = importlib.util.spec_from_file_location('lh', str(HERE / 'check-layout-health.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lh = _load_lh()

SURGERY_ORDER = ['delete', 'align', 'hierarchy', 'ratio']
SURGERIES = set(SURGERY_ORDER)
INTENSITY_ALLOWED = {
    'light': {'delete', 'align'},
    'medium': {'delete', 'align', 'hierarchy', 'ratio'},
    'heavy': {'delete', 'align', 'hierarchy', 'ratio'},
}
PAGE_ORDER = {'cover': 0, 'section': 1, 'body': 2, 'end': 3}


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def fail(msg, code=2):
    print('✗ %s' % msg, file=sys.stderr)
    return code


# ───────────────────────── 模型取数（含离线）─────────────────────────
def model_of(path):
    ext = path.suffix.lower()
    if ext in ('.html', '.htm'):
        return lh.model_from_html(path)
    if ext == '.pptx':
        return lh.model_from_pptx(path)
    if ext in ('.png', '.jpg', '.jpeg', '.pdf'):
        raise NotImplementedError(
            '入口暂不支持：%s。截图／PDF 要等「结构重建双入口」卡的抽取层到场；'
            '本脚本不假装能读图，⛔ 不把 OCR 当版面读数。' % ext)
    raise NotImplementedError('入口不认识：%s（只收 .html／.htm／.pptx）' % ext)


# ───────────────────────── plan 生成 ─────────────────────────
def _grid_snap(x, cw):
    grid = [cw * i / 12.5 for i in range(13)]
    return min(grid, key=lambda g: abs(g - x))


def build_plan(model, intensity, src):
    diag = lh.analyse(model, lh._l1_builtin(model))
    ops = []
    merges = []
    pages = model['pages']
    for pg, row in zip(pages, diag['pages']):
        cw = pg['canvas']['w'] or 1
        seen_text = set()
        for e in pg['elements']:
            # delete：重复标签（同页同文第二次出现）
            key = re.sub(r'\s+', '', e['text'])
            if e['kind'] == 'text' and key and key in seen_text:
                ops.append({'page': pg['index'], 'element': e['id'], 'surgery': 'delete',
                            'before': {'text': e['text'][:40]}, 'after': None,
                            'criterion': 'L2-5', 'note': '同页重复标签，保留第一次出现'})
                continue
            if key:
                seen_text.add(key)
            # align：整列吸附——同列一起挪，⛔ 不单挪一块（单挪会把一列拆成两列）
            pass
        # align：按列聚合，整列吸附到 8% 栅格；列里有满幅出血块就整列不动（⛔ 拆列会多出一列）
        col_tol = cw * 0.01
        clusters = []
        for e in pg['elements']:
            for c in clusters:
                if abs(e['x'] - c['x']) <= col_tol:
                    c['items'].append(e)
                    break
            else:
                clusters.append({'x': e['x'], 'items': [e]})
        for c in clusters:
            if any(e['w'] >= cw * 0.9 for e in c['items']):
                continue
            lx = c['x'] / cw
            if min(abs(lx - i / 12.5) for i in range(13)) <= 0.015:
                continue
            target = _grid_snap(c['x'], cw)
            if abs(target - c['x']) < 0.5:
                continue
            for e in c['items']:
                ops.append({'page': pg['index'], 'element': e['id'], 'surgery': 'align',
                            'before': {'x': round(e['x'], 2)}, 'after': {'x': round(target, 2)},
                            'criterion': 'L2-4', 'note': '整列吸附 8%% 栅格（%.1f→%.1f）' % (c['x'], target)})

        # hierarchy：层级数 >3 时把中间档并到最近的三档
        fonts = sorted({round(e['font_pt'], 1) for e in pg['elements']
                        if e['kind'] == 'text' and e['font_pt'] > 0})
        if intensity in ('medium', 'heavy') and len(fonts) > 3:
            keep = [fonts[0], fonts[len(fonts) // 2], fonts[-1]]
            for e in pg['elements']:
                if e['kind'] != 'text' or e['font_pt'] <= 0 or not e.get('leaf', True):
                    continue
                nearest = min(keep, key=lambda k: abs(k - e['font_pt']))
                if abs(nearest - e['font_pt']) >= 0.2:
                    ops.append({'page': pg['index'], 'element': e['id'], 'surgery': 'hierarchy',
                                'before': {'font_pt': e['font_pt']}, 'after': {'font_pt': nearest},
                                'criterion': 'L3-1', 'note': '三档压层级，字形与字体族不动'})
        # ratio：主边距越界（<4% 或 >10%）时把内容宽度收到 84%
        l1page = next((p for p in diag['l1']['pages'] if p['page'] == pg['index']), None)
        if intensity in ('medium', 'heavy') and l1page:
            m = l1page.get('margin_share')
            if m is not None and m > lh.TH['margin_max']:
                widest = max(pg['elements'], key=lambda e: e['w']) if pg['elements'] else None
                if widest:
                    ops.append({'page': pg['index'], 'element': widest['id'], 'surgery': 'ratio',
                                'before': {'width_pct': round(widest['w'] / cw * 100, 1)},
                                'after': {'width_pct': 84.0},
                                'criterion': 'L1-4', 'note': '主边距 %.1f%% 越界 ⇒ 内容宽 84%%' % (m * 100)})
    # medium/heavy：近空页并入上一页（每条必须写理由）
    if intensity in ('medium', 'heavy'):
        for i, pg in enumerate(pages[1:], start=1):
            chars = sum(len(e['text']) for e in pg['elements'] if e['kind'] == 'text')
            kind = (pg.get('style') or '').lower()
            has_img = any(e['kind'] == 'image' for e in pg['elements'])
            if (0 < chars < 12 and not has_img and kind not in ('cover', 'section', 'end')
                    and pages[i - 1]['index'] not in [m['from'] for m in merges]):
                merges.append({'from': pg['index'], 'to': pages[i - 1]['index'],
                               'reason': '本页正文 %d 字 < 12 且无图，独立成页只留白；并入上一页同题收口' % chars})
    order = None
    if intensity == 'heavy':
        def kind_of(pg):
            st = (pg.get('style') or '').lower()
            if 'cover' in st or pg['index'] == 1:
                return 'cover'
            if 'section' in st:
                return 'section'
            if 'end' in st:
                return 'end'
            return 'body'
        order = [p['index'] for p in sorted(pages, key=lambda p: (PAGE_ORDER[kind_of(p)], p['index']))]
        if order == [p['index'] for p in pages]:
            order = None  # 原本就顺，不假装重排

    ordered_ops = sorted(ops, key=lambda o: (o['page'], SURGERY_ORDER.index(o['surgery'])
                                             if o['surgery'] in SURGERIES else 9))
    return {
        'version': 1,
        'input': str(Path(src).resolve()),
        'input_sha256': sha256(Path(src)),
        'format': model.get('format', ''),
        'intensity': intensity,
        'created_at': now(),
        'diag_before': {r['page']: {k: r[k] for k in ('columns', 'spacing_cv', 'centroid_offset',
                                                      'levels', 'size_ratio', 'offgrid')}
                        for r in diag['pages']},
        'ops': ordered_ops,
        'merges': merges,
        'reorder': order,
        'readback': {'required': intensity == 'heavy', 'done': False, 'artifact': None},
    }


# ───────────────────────── schema ─────────────────────────
def validate_plan(plan, where='plan'):
    if not isinstance(plan, dict):
        raise ValueError('%s 不是 JSON 对象' % where)
    if plan.get('version') != 1:
        raise ValueError('%s.version 只认 1' % where)
    intensity = plan.get('intensity')
    if intensity not in INTENSITY_ALLOWED:
        raise ValueError('%s.intensity 只认 light／medium／heavy，收到 %r' % (where, intensity))
    if not plan.get('input') or not plan.get('input_sha256'):
        raise ValueError('%s 缺 input／input_sha256：⛔ 认不出来源就无法证明原件没被改' % where)
    ops = plan.get('ops')
    if not isinstance(ops, list):
        raise ValueError('%s.ops 必须是数组' % where)
    allowed = INTENSITY_ALLOWED[intensity]
    for i, op in enumerate(ops):
        if not isinstance(op, dict):
            raise ValueError('%s.ops[%d] 不是对象' % (where, i))
        surgery = op.get('surgery')
        if surgery not in SURGERIES:
            raise ValueError('%s.ops[%d].surgery=%r ⛔ 拒收：只允许 delete／align／hierarchy／ratio'
                             '（改文案／换主题色／替换图片都不在这四类里）' % (where, i, surgery))
        if surgery not in allowed:
            raise ValueError('%s.ops[%d].surgery=%s 越档：%s 档只做 %s'
                             % (where, i, surgery, intensity, '／'.join(sorted(allowed))))
        if not isinstance(op.get('page'), int) or op['page'] < 1:
            raise ValueError('%s.ops[%d].page 必须是正整数' % (where, i))
        if not isinstance(op.get('element'), str) or not re.fullmatch(r'p\d+[cs]\d+', op['element']):
            raise ValueError('%s.ops[%d].element 形状要 p<页>c<子序号>（HTML）或 p<页>s<形状序号>（PPTX）'
                             % (where, i))
        for key in ('before', 'after', 'criterion'):
            if key not in op:
                raise ValueError('%s.ops[%d] 缺 %s：plan 要能回答「改前／改后／凭什么」' % (where, i, key))
    merges = plan.get('merges') or []
    if intensity == 'light' and merges:
        raise ValueError('%s.merges 非空：light 档 ⛔ 绝不并页' % where)
    for i, m in enumerate(merges):
        if not m.get('reason'):
            raise ValueError('%s.merges[%d] 缺 reason：中改并页必须写理由' % (where, i))
        if not isinstance(m.get('from'), int) or not isinstance(m.get('to'), int):
            raise ValueError('%s.merges[%d] 的 from／to 必须是页号' % (where, i))
    if intensity == 'light' and plan.get('reorder'):
        raise ValueError('%s.reorder 非空：light 档 ⛔ 不改页序' % where)
    if intensity == 'heavy':
        rb = plan.get('readback') or {}
        if rb.get('required') is not True:
            raise ValueError('%s.readback.required 必须为 true：重排档必须回读一轮' % where)
    return True


# ───────────────────────── apply：HTML ─────────────────────────
def _sections(doc):
    secs = doc.xpath('//div[contains(@class,"deck")]/section[contains(@class,"slide")]')
    if not secs:
        secs = doc.xpath('//section[contains(@class,"slide")]')
    return secs


def _children(sec):
    return [c for c in sec if isinstance(c.tag, str)]


def _apply_html(plan, src_text, out_path):
    from lxml import html as LH
    doc = LH.fromstring(src_text)
    secs = _sections(doc)
    if not secs:
        raise ValueError('页面里找不到 section.slide：入口不对？')
    by_page = {i + 1: sec for i, sec in enumerate(secs)}
    rules = []
    # 先标 data-lh，便于 CSS 精确命中（⛔ 不改文本）
    for pno, sec in by_page.items():
        for ci, child in enumerate(_children(sec), 1):
            child.set('data-lh', 'p%dc%d' % (pno, ci))
    for idx, op in enumerate(plan['ops']):
        pno = op['page']
        sec = by_page.get(pno)
        if sec is None:
            raise ValueError('ops[%d] 指向第 %d 页，但产物只有 %d 页' % (idx, pno, len(secs)))
        kids = _children(sec)
        m = re.fullmatch(r'p(\d+)c(\d+)', op['element'])
        ci = int(m.group(2)) if m else 0
        if ci < 1 or ci > len(kids):
            raise ValueError('ops[%d] 子序号 %s 越界（第 %d 页只有 %d 个顶层元素）'
                             % (idx, op['element'], pno, len(kids)))
        sel = '[data-lh="%s"]' % op['element']
        if op['surgery'] == 'delete':
            rules.append('%s{display:none !important}' % sel)
        elif op['surgery'] == 'align':
            after = op.get('after') or {}
            before = op.get('before') or {}
            dx = float(after.get('x', before.get('x', 0))) - float(before.get('x', 0))
            rules.append('%s{position:relative;left:%.2fpt !important}' % (sel, dx * 0.75))
        elif op['surgery'] == 'hierarchy':
            rules.append('%s{font-size:%.2fpt !important}' % (sel, float(op['after']['font_pt'])))
        elif op['surgery'] == 'ratio':
            rules.append('%s{width:%.1f%% !important;max-width:%.1f%% !important}'
                         % (sel, float(op['after']['width_pct']), float(op['after']['width_pct'])))
    # 并页：把源页子元素搬进目标页，源页隐藏（文本仍在 DOM 里 ⇒ 对账不漂移）
    for merge in plan.get('merges') or []:
        src_sec = by_page.get(merge['from'])
        dst_sec = by_page.get(merge['to'])
        if src_sec is None or dst_sec is None:
            raise ValueError('并页 %s→%s 指向不存在的页' % (merge['from'], merge['to']))
        for child in _children(src_sec):
            dst_sec.append(child)
        src_sec.set('data-merged-into', str(merge['to']))
        rules.append('[data-lh-merged="%d"]{display:none !important}' % merge['from'])
        src_sec.set('data-lh-merged', str(merge['from']))
    # 重排
    if plan.get('reorder'):
        parent = by_page[1].getparent()
        for pno in plan['reorder']:
            if pno not in by_page:
                raise ValueError('reorder 指向不存在的页 %s' % pno)
            parent.append(by_page[pno])
    # 样式块
    style = '\n'.join(rules)
    if style:
        node = LH.fragment_fromstring('<style id="lescio-restyle">%s</style>' % style)
        head = doc.find('.//head')
        if head is not None:
            head.append(node)
        else:
            doc.insert(0, node)
    out = LH.tostring(doc, encoding='unicode', method='html')
    if src_text.lstrip().lower().startswith('<!doctype'):
        out = '<!DOCTYPE html>\n' + re.sub(r'^<!DOCTYPE[^>]*>\s*', '', out, flags=re.I)
    out_path.write_text(out, encoding='utf-8')


# ───────────────────────── apply：PPTX ─────────────────────────
def _apply_pptx(plan, src, out_path):
    from pptx import Presentation
    from pptx.util import Emu, Pt
    import copy as _copy

    prs = Presentation(str(src))
    slides = list(prs.slides)
    by_page = {i + 1: s for i, s in enumerate(slides)}
    for idx, op in enumerate(plan['ops']):
        pno = op['page']
        slide = by_page.get(pno)
        if slide is None:
            raise ValueError('ops[%d] 指向第 %d 页，但产物只有 %d 页' % (idx, pno, len(slides)))
        m = re.fullmatch(r'p(\d+)s(\d+)', op['element'])
        si = int(m.group(2)) if m else 0
        shapes = list(slide.shapes)
        if si < 1 or si > len(shapes):
            raise ValueError('ops[%d] 形状序号 %s 越界' % (idx, op['element']))
        sh = shapes[si - 1]
        if op['surgery'] == 'delete':
            sh._element.getparent().remove(sh._element)
        elif op['surgery'] == 'align':
            after = op.get('after') or {}
            before = op.get('before') or {}
            dx = float(after.get('x', before.get('x', 0))) - float(before.get('x', 0))
            sh.left = Emu(int(sh.left + dx * 12700))
        elif op['surgery'] == 'hierarchy':
            if sh.has_text_frame:
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(float(op['after']['font_pt']))
        elif op['surgery'] == 'ratio':
            pct = float(op['after']['width_pct']) / 100.0
            sh.width = Emu(int(prs.slide_width * pct))
    # 并页（PPTX）：把源页形状深拷进目标页，删除源页
    for merge in plan.get('merges') or []:
        src_s = by_page.get(merge['from'])
        dst_s = by_page.get(merge['to'])
        if src_s is None or dst_s is None:
            raise ValueError('并页 %s→%s 指向不存在的页' % (merge['from'], merge['to']))
        for sh in list(src_s.shapes):
            dst_s.shapes._spTree.append(_copy.deepcopy(sh._element))
        rid = prs.slides._sldIdLst[merge['from'] - 1]
        prs.part.drop_rel(rid.rId)
        prs.slides._sldIdLst.remove(rid)
    if plan.get('reorder'):
        sld_lst = prs.slides._sldIdLst
        ids = list(sld_lst)
        order = [p - 1 for p in plan['reorder']]
        if sorted(order) != list(range(len(ids))):
            raise ValueError('reorder 不是 1..N 的排列：%s' % plan['reorder'])
        for el in ids:
            sld_lst.remove(el)
        for i in order:
            sld_lst.append(ids[i])
    prs.save(str(out_path))


# ───────────────────────── 对账（内容零漂移）─────────────────────────
NUM = re.compile(r'\d+(?:[.,]\d+)*\s*(?:%|％|pt|px|mm|cm|km|kg|g|万|亿|元|美元|人|页|年|月|日)?')
QUOTED = re.compile(r'[「『《“"]([^」』》”"]{2,40})[」』》”"]')
LATIN = re.compile(r'[A-Za-z][A-Za-z0-9._-]{1,30}')
NOTE_HINT = re.compile(r'^(备注|注[:：]|来源[:：]|Source:|Note[:：])', re.I)


def tokens_of(model):
    toks = {'numbers': [], 'quoted': [], 'latin': [], 'notes': [], 'pages': []}
    for pg in model['pages']:
        toks['pages'].append(pg['title'].strip())
        for e in pg['elements']:
            t = e.get('text') or ''
            if not t:
                continue
            toks['numbers'] += NUM.findall(t)
            toks['quoted'] += QUOTED.findall(t)
            toks['latin'] += LATIN.findall(t)
            if NOTE_HINT.match(t):
                toks['notes'].append(re.sub(r'\s+', '', t))
    return {k: sorted(v) for k, v in toks.items()}


def parity_report(before_model, after_model):
    b = tokens_of(before_model)
    a = tokens_of(after_model)
    drift = []
    for key in ('numbers', 'quoted', 'latin', 'notes', 'pages'):
        from collections import Counter
        cb, ca = Counter(b[key]), Counter(a[key])
        missing = list((cb - ca).elements())
        extra = list((ca - cb).elements())
        if missing or extra:
            drift.append({'kind': key, 'missing': missing[:20], 'extra': extra[:20]})
    return {'verdict': 'pass' if not drift else 'fail', 'drift': drift,
            'counts': {k: len(b[k]) for k in b}}


# ───────────────────────── 子命令 ─────────────────────────
def cmd_plan(args):
    src = Path(args.input)
    if not src.is_file():
        return fail('输入不存在：%s' % src)
    try:
        if args.model:
            model = json.loads(Path(args.model).read_text(encoding='utf-8'))
        else:
            model = model_of(src)
    except NotImplementedError as exc:
        return fail(str(exc))
    except RuntimeError as exc:
        return fail('环境类：%s' % exc, 3)
    plan = build_plan(model, args.intensity, src)
    validate_plan(plan)
    out = Path(args.out or (src.with_name(src.stem + '-restyle-plan.json')))
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    print('✓ plan 已出：%s' % out)
    print('  档位 %s · %d 条手术 · %d 条并页 · %s'
          % (plan['intensity'], len(plan['ops']), len(plan['merges']),
             '重排 ' + str(plan['reorder']) if plan['reorder'] else '不重排'))
    for op in plan['ops']:
        print('  · 第%d页 %s %s：%s' % (op['page'], op['element'], op['surgery'], op['note']))
    return 0


def _validate_source(plan):
    src = Path(plan['input'])
    if not src.is_file():
        raise ValueError('原件不存在：%s' % src)
    if sha256(src) != plan['input_sha256']:
        raise ValueError('原件 sha256 与 plan 不符：原件被改过，⛔ 不拿旧 plan 往上盖')


def cmd_apply(args):
    plan_path = Path(args.plan)
    if not plan_path.is_file():
        return fail('没有 plan：⛔ 无 restyle-plan.json 不许改件（%s）' % plan_path)
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    try:
        validate_plan(plan)
        _validate_source(plan)
    except ValueError as exc:
        return fail(str(exc))
    src = Path(plan['input'])
    out = Path(args.out) if args.out else src.with_name(src.stem + '-restyled' + src.suffix)
    if out.resolve() == src.resolve():
        return fail('产物路径＝原件路径：⛔ 原地覆盖被拒（原文件只读打开）')
    before = sha256(src)
    tmpp = out.with_suffix(out.suffix + '.part')
    try:
        if plan['format'] == 'html':
            _apply_html(plan, src.read_text(encoding='utf-8'), tmpp)
        elif plan['format'] == 'pptx':
            _apply_pptx(plan, src, tmpp)
        else:
            return fail('plan.format 不认识：%r' % plan['format'])
        if args.interrupt_after is not None and args.interrupt_after < len(plan['ops']):
            print('⚠ 模拟中断：plan 执行到第 %d 条就退出（原件未动、产物不落）' % args.interrupt_after,
                  file=sys.stderr)
            return 75
        os.replace(tmpp, out)
    finally:
        if tmpp.exists():
            tmpp.unlink()
    if sha256(src) != before:
        return fail('原件哈希变了：⛔ 这不该发生，立刻停手')
    if args.json:
        print(json.dumps({'ok': True, 'product': str(out), 'sha256': sha256(out),
                          'source_sha256': before, 'ops': len(plan['ops'])}, ensure_ascii=False))
    else:
        print('✓ 产物：%s' % out)
        print('  原件 sha256 %s（未动）' % before[:16])
        print('  产物 sha256 %s' % sha256(out)[:16])
        print('  手术 %d 条 · 并页 %d 条%s'
              % (len(plan['ops']), len(plan.get('merges') or []),
                 ' · 重排 ' + str(plan['reorder']) if plan.get('reorder') else ''))
    return 0


def cmd_parity(args):
    if args.before and args.after:
        bm = json.loads(Path(args.before).read_text(encoding='utf-8'))
        am = json.loads(Path(args.after).read_text(encoding='utf-8'))
    elif args.before_file and args.after_file:
        try:
            bm = model_of(Path(args.before_file))
            am = model_of(Path(args.after_file))
        except (NotImplementedError, RuntimeError) as exc:
            return fail('取数失败：%s' % exc, 3)
    else:
        return fail('parity 要 --before/--after（模型 JSON）或 --before-file/--after-file')
    rep = parity_report(bm, am)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep['verdict'] == 'pass' else 1


def cmd_verify(args):
    plan = json.loads(Path(args.plan).read_text(encoding='utf-8'))
    validate_plan(plan)
    src = Path(plan['input'])
    prod = Path(args.product)
    if not prod.is_file():
        return fail('产物不存在：%s' % prod)
    before_model = model_of(src)
    after_model = model_of(prod)
    par = parity_report(before_model, after_model)
    before_diag = lh.analyse(before_model, lh._l1_builtin(before_model))
    after_diag = lh.analyse(after_model, lh._l1_builtin(after_model))
    fit = None
    if args.fit and plan['format'] == 'html':
        p = subprocess.run([sys.executable, str(HERE / 'check-fit.py'), str(prod), '--json'],
                           capture_output=True, text=True, timeout=300)
        try:
            fit = json.loads(p.stdout)
        except Exception:
            fit = {'verdict': 'unknown', 'rc': p.returncode, 'out': (p.stdout + p.stderr)[-400:]}
    keys = ('columns', 'spacing_cv', 'centroid_offset', 'levels', 'size_ratio', 'offgrid')
    before = {r['page']: {k: r[k] for k in keys} for r in before_diag['pages']}
    after = {r['page']: {k: r[k] for k in keys} for r in after_diag['pages']}
    # 回读判「不退化」，⛔ 不拿「审美全绿」当门槛：间距方差受版式族 CSS gap 控制，四类手术改不了
    regressed = []
    for page, av in after.items():
        bv = before.get(page)
        if not bv:
            continue
        for k in keys:
            if k in ('spacing_cv', 'centroid_offset'):
                tol = 0.10 if k == 'spacing_cv' else 0.02
                if av[k] > bv[k] + tol:
                    regressed.append({'page': page, 'metric': k, 'before': bv[k], 'after': av[k]})
            elif av[k] > bv[k]:
                regressed.append({'page': page, 'metric': k, 'before': bv[k], 'after': av[k]})
    report = {
        'parity': par,
        'before': before,
        'after': after,
        'l1_before': before_diag['l1'],
        'l1_after': after_diag['l1'],
        'health_before': before_diag['verdict'],
        'health_after': after_diag['verdict'],
        'regressed': regressed,
        'fit': fit,
        'verdict': 'pass' if (par['verdict'] == 'pass' and not regressed
                              and (fit is None or fit.get('verdict') == 'pass')) else 'fail',
    }
    if plan['intensity'] == 'heavy':
        plan['readback'] = {'required': True, 'done': True, 'artifact': str(prod),
                            'at': now(), 'after_verdict': after_diag['verdict']}
        Path(args.plan).write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['verdict'] == 'pass' else 1


def cmd_rollback(args):
    plan = json.loads(Path(args.plan).read_text(encoding='utf-8'))
    src = Path(plan['input'])
    if not src.is_file():
        return fail('原件不存在：%s（plan 里有原件 sha，可据此取证）' % src)
    ok = sha256(src) == plan['input_sha256']
    print('原件 sha256 %s plan 记录 %s ⇒ %s'
          % (sha256(src)[:16], plan['input_sha256'][:16], '未动，可直接留用' if ok else '已变，⛔ 不能静默回滚'))
    if args.purge:
        prod = Path(args.product) if args.product else src.with_name(src.stem + '-restyled' + src.suffix)
        if prod.is_file():
            prod.unlink()
            print('已删产物 %s（原件仍在，回滚完成）' % prod)
        else:
            print('产物本来就不在：%s' % prod)
    return 0 if ok else 1



# ───────────────────────── 回读：只收结构化 diff，⛔ 不收自然语言指令 ─────────────────────────
DIFF_FIELDS = {'page', 'issue', 'current', 'expected', 'criterion'}
DIFF_ISSUES = {'overflow', 'overlap', 'misalign', 'hierarchy', 'density', 'ratio', 'color-contrast'}


def validate_diff(diff):
    """回读单：最多一轮、最多 3 页，只交结构化 diff（页号／问题类型／现状值／期望值／判据编号）。

    ⛔ 拒收「再往左一点」「整体更高级些」这类自然语言指令——那会把改件拉回
    「凭一句话返修」的无上限循环（本卡的 forbidden 第一条）。
    """
    if not isinstance(diff, dict):
        raise ValueError('回读单必须是 JSON 对象')
    rnd = diff.get('round')
    if rnd not in (1,):
        raise ValueError('回读只允许一轮（round 必须为 1，收到 %r）' % rnd)
    items = diff.get('items')
    if not isinstance(items, list) or not items:
        raise ValueError('回读单 items 必须是非空数组')
    pages = set()
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            raise ValueError('items[%d] 不是对象' % i)
        extra = set(it) - DIFF_FIELDS
        if extra:
            raise ValueError('items[%d] 含非结构化字段 %s：回读只收 %s'
                             % (i, '、'.join(sorted(extra)), '／'.join(sorted(DIFF_FIELDS))))
        for key in DIFF_FIELDS:
            if key not in it:
                raise ValueError('items[%d] 缺 %s' % (i, key))
        if not isinstance(it['page'], int) or it['page'] < 1:
            raise ValueError('items[%d].page 必须是正整数' % i)
        if it['issue'] not in DIFF_ISSUES:
            raise ValueError('items[%d].issue=%r 不在问题类型表里：%s'
                             % (i, it['issue'], '／'.join(sorted(DIFF_ISSUES))))
        text = ' '.join(str(it[k]) for k in ('current', 'expected', 'criterion'))
        if re.search(r'[。！？；]|请|改成|再|稍微|一点|整体|风格|好看', text):
            raise ValueError('items[%d] 像自然语言指令（%r）：⛔ 只收数值／判据编号' % (i, text[:40]))
        pages.add(it['page'])
    if len(pages) > 3:
        raise ValueError('回读最多挑 3 页，收到 %d 页：%s' % (len(pages), sorted(pages)))
    return True


def cmd_review(args):
    if args.degraded:
        out = {'mode': 'degraded', 'reason': '无多模态通道：只跑读数闸（L1/L2/L3＋check-fit），'
                                            'result.md 必须明写「视觉检视未做」',
               'items': [], 'round': 1}
        text = json.dumps(out, ensure_ascii=False, indent=2)
        print(text)
        if args.out:
            Path(args.out).write_text(text, encoding='utf-8')
        return 0
    if not args.diff:
        return fail('review 要 --diff <回读单.json>，或 --degraded 明写降级')
    diff = json.loads(Path(args.diff).read_text(encoding='utf-8'))
    try:
        validate_diff(diff)
    except ValueError as exc:
        return fail(str(exc))
    print('✓ 回读单收下：第 %s 页 · %d 条 · 判据 %s'
          % (sorted({i['page'] for i in diff['items']}), len(diff['items']),
             '、'.join(sorted({i['criterion'] for i in diff['items']}))))
    if args.out:
        Path(args.out).write_text(json.dumps(diff, ensure_ascii=False, indent=2), encoding='utf-8')
    return 0

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('plan')
    p.add_argument('--input', required=True)
    p.add_argument('--intensity', required=True, choices=sorted(INTENSITY_ALLOWED))
    p.add_argument('--out')
    p.add_argument('--model', help='离线页面模型 JSON（测试用；不传则真取数）')
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser('apply')
    p.add_argument('--plan', required=True)
    p.add_argument('--out')
    p.add_argument('--json', action='store_true')
    p.add_argument('--interrupt-after', type=int)
    p.set_defaults(func=cmd_apply)

    p = sub.add_parser('parity')
    p.add_argument('--before')
    p.add_argument('--after')
    p.add_argument('--before-file')
    p.add_argument('--after-file')
    p.set_defaults(func=cmd_parity)

    p = sub.add_parser('verify')
    p.add_argument('--plan', required=True)
    p.add_argument('--product', required=True)
    p.add_argument('--out')
    p.add_argument('--fit', action='store_true')
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser('review')
    p.add_argument('--diff')
    p.add_argument('--degraded', action='store_true')
    p.add_argument('--out')
    p.set_defaults(func=cmd_review)

    p = sub.add_parser('rollback')
    p.add_argument('--plan', required=True)
    p.add_argument('--product')
    p.add_argument('--purge', action='store_true')
    p.set_defaults(func=cmd_rollback)

    args = ap.parse_args()
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
