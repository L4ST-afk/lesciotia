#!/usr/bin/env python3
"""大纲闸（文案层）：D1–D8 逐页判，⛔ 不给总分、不给形容词。

为什么要这一支（2026-12-02，61201LN）：
  「大纲像目录、页内像草稿」是通病——人一眼能看出，机器却一直没判据。
  本闸把四件事变成可机判：每页一句可证伪的主张、证据能落回原文、
  页序有承接、页内三件套（结论句标题／带数结论／字数带正文）。

D1 主张可证伪（禁空／禁目录词表）      D2 证据指针可定位（落不到必须标「待证」）
D3 论证链字段齐（承上／启下／断点）      D4 主张数与正文字数
D5 页数与时长算式一致                    D6 标题是结论句（名词短语判标签）
D7 重点结论含数字或证据指针              D8 正文字数带与套话黑名单

子命令：
  check   --outline outline.md [--source 原文.md] [--json]
  repair  --outline outline.md --page 4 --patch patch.json --out new.md [--recheck]
  confirm --outline outline.md --candidates options.json [--json]

退出码：0 全绿；1 有页判红；2 输入不可读／格式认不出。
"""
import argparse
import json
import re
import sys
from pathlib import Path

PAGE_RE = re.compile(r'^#{2,4}\s*(?:第\s*)?(\d+)\s*页(?:\s*[·:：]\s*(.*))?$', re.M)
FIELD_RE = re.compile(r'^\s*[-*]\s*(主张|证据|承接|铺垫|图位|重点结论|正文|标题)\s*[:：]\s*(.*)$', re.M)
HEADER_COUNT_RE = re.compile(r'(?:页数|Slide Count)\s*[:：]?\s*(\d+)\s*(?:页|slides?)?', re.I)
FORMULA_RE = re.compile(r'(\d+)\s*分钟\s*[×xX*]\s*([\d.]+)\s*页\s*/\s*分钟\s*=\s*(\d+)\s*页')
LOC_RE = re.compile(r'L\d+\s*[-–]\s*L?\d+|第\s*\d+\s*段|§\s*[\w.\-]+|「[^」]{2,60}」')
HEDGE_RE = re.compile(r'待证')

DIR_WORDS = ('背景', '现状', '意义', '概述', '介绍', '目录', '总结', '回顾', '展望',
             '议程', '团队介绍', '产品介绍', '市场分析', '行业分析', '核心观点')
LABEL_WORDS = ('市场现状', '产品介绍', '项目背景', '公司简介', '团队介绍', '总结',
               '下一步', '目录', '议程', '概述', '背景', '意义')
PRED = ('是', '为', '将', '使', '让', '能', '可', '应', '须', '需', '要', '带来', '决定',
        '导致', '降低', '提升', '增加', '减少', '超过', '低于', '高于', '达到', '没有',
        '不', '比', '把', '被', '会', '已', '正', '取决于', '意味着',
        '做', '动', '走', '落', '换', '改', '压', '花', '省', '分')
HOLLOW = ('很重要', '意义重大', '效果显著', '前景广阔', '十分关键', '至关重要',
          '有助于', '提升了竞争力', '具有重要价值')
CLICHE = ('随着', '众所周知', '由此可见', '不言而喻', '综上所述', '一定程度上',
          '在当今', '日益', '不断深入', '高度重视')

BAND_DEFAULT = (120, 260)
BAND_RE = re.compile(r'字数带\s*[:：]\s*(\d+)\s*[-–~]\s*(\d+)')


def fail(msg, code=2):
    print('✗ %s' % msg, file=sys.stderr)
    return code


def strip_md(s):
    return re.sub(r'[`*_#>]', '', s).strip()


def paragraphs(text):
    return [p for p in re.split(r'\n\s*\n', text) if p.strip()]


def locatable(loc, source):
    """证据指针能不能落回原文：行区间／段号／§标题／引文。"""
    if HEDGE_RE.search(loc):
        return True, '待证'
    src = source or ''
    lines = src.splitlines()
    for m in re.finditer(r'L(\d+)\s*[-–]\s*L?(\d+)', loc):
        a, b = int(m.group(1)), int(m.group(2))
        if 1 <= a <= len(lines) and 1 <= b <= len(lines):
            return True, 'L%d-%d/%d行' % (a, b, len(lines))
    for m in re.finditer(r'第\s*(\d+)\s*段', loc):
        ps = paragraphs(src)
        if 1 <= int(m.group(1)) <= len(ps):
            return True, '第%s段/%d段' % (m.group(1), len(ps))
    for m in re.finditer(r'§\s*([\w.\-]+)', loc):
        if re.search(r'^#{1,6}.*' + re.escape(m.group(1)), src, re.M):
            return True, '§%s' % m.group(1)
    for m in re.finditer(r'「([^」]{2,60})」', loc):
        if m.group(1) in src:
            return True, '引文命中'
    return False, '落不到'


def parse(outline_text):
    pages = []
    matches = list(PAGE_RE.finditer(outline_text))
    head = outline_text[:matches[0].start()] if matches else outline_text
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(outline_text)
        block = outline_text[m.start():end]
        fields = {}
        for fm in FIELD_RE.finditer(block):
            fields.setdefault(fm.group(1), []).append(fm.group(2).strip())
        band = BAND_RE.search(block)
        pages.append({
            'page': int(m.group(1)),
            'title': strip_md(m.group(2) or ''),
            'fields': fields,
            'band': (int(band.group(1)), int(band.group(2))) if band else BAND_DEFAULT,
            'raw': block,
        })
    return head, pages


def has_predicate(s):
    return any(w in s for w in PRED)


def claim_ok(claim, title):
    if not claim:
        return 'D1-1 主张为空'
    c = strip_md(claim)
    if len(c) < 8:
        return 'D1-2 主张太短（%d 字）' % len(c)
    if any(w in c for w in DIR_WORDS) and not re.search(r'\d', c):
        return 'D1-3 目录词：%s' % next(w for w in DIR_WORDS if w in c)
    if not has_predicate(c) and not re.search(r'\d', c):
        return 'D1-4 无可证伪谓词（像名词短语）'
    if title and c == strip_md(title):
        return 'D1-5 主张＝标题复述'
    return None


def title_ok(title):
    t = strip_md(title)
    if not t:
        return 'D6-1 标题为空'
    if len(t) > 40:
        return 'D6-2 标题超 40 字'
    if t in LABEL_WORDS or any(t == w for w in DIR_WORDS):
        return 'D6-3 标题是标签（%s）' % t
    if not has_predicate(t):
        return 'D6-4 标题不是结论句（无谓词）'
    return None


def conclusion_ok(concl):
    if not concl:
        return 'D7-1 缺重点结论'
    c = strip_md(concl)
    if not re.search(r'\d', c) and not LOC_RE.search(c):
        if any(w in c for w in HOLLOW) or len(c) < 12:
            return 'D7-2 空判断（无数字、无指针）'
        return 'D7-3 结论无数字也无证据指针'
    return None


def body_ok(body, band):
    if not body:
        return 'D8-1 正文为空'
    b = strip_md(body)
    lo, hi = band
    if len(b) < lo:
        return 'D8-2 正文 %d 字 < %d' % (len(b), lo)
    if len(b) > hi:
        return 'D8-3 正文 %d 字 > %d' % (len(b), hi)
    for w in CLICHE:
        if w in b:
            return 'D8-4 套话「%s」' % w
    return None


def check(outline_path, source_path=None, minutes=None, pages_want=None):
    text = Path(outline_path).read_text(encoding='utf-8')
    source = Path(source_path).read_text(encoding='utf-8') if source_path and Path(source_path).is_file() else ''
    head, pages = parse(text)
    if not pages:
        raise ValueError('认不出页面块：要有「## 第N页 · 结论句标题」；'
                         '旧 references/outline-template.md 只是骨架（无页块），'
                         '不能直接当大纲交付——按 references/outline-distill.md 落页后再跑')
    rows = []
    for pg in pages:
        f = pg['fields']
        claim = (f.get('主张') or [''])[0]
        evidence = (f.get('证据') or [''])[0]
        carry = (f.get('承接') or [''])[0]
        setup = (f.get('铺垫') or [''])[0]
        concl = (f.get('重点结论') or [''])[0]
        body = (f.get('正文') or [''])[0]
        fails = []
        ev_state = '缺'
        if evidence:
            ok, where = locatable(evidence, source)
            ev_state = where if ok else '落不到'
        if e := claim_ok(claim, pg['title']):
            fails.append(e)
        if not evidence:
            fails.append('D2-1 缺证据指针')
        else:
            ok, where = locatable(evidence, source)
            if not ok:
                fails.append('D2-2 证据落不到原文（%s）且未标待证' % evidence[:24])
            elif where == '待证':
                fails.append('D2-3 证据标了待证（人签项）') if False else None
        if not carry or not setup:
            fails.append('D3-1 论证链缺字段（承接／铺垫）')
        elif ('断点' in carry or '断点' in setup) and not re.search(r'断点[：:].+', carry + setup):
            fails.append('D3-2 标了断点没写原因')
        claims = f.get('主张') or []
        if len(claims) > 2:
            fails.append('D4-1 主张 %d 条 > 2' % len(claims))
        if e := title_ok(pg['title']):
            fails.append(e)
        if e := conclusion_ok(concl):
            fails.append(e)
        if e := body_ok(body, pg['band']):
            fails.append(e)
        rows.append({
            'page': pg['page'], 'title': pg['title'], 'claim': strip_md(claim),
            'evidence': evidence, 'carry': strip_md(carry), 'setup': strip_md(setup),
            'conclusion': strip_md(concl), 'chars': len(strip_md(body)),
            'evidence_state': ev_state,
            'band': pg['band'], 'fails': fails, 'verdict': 'pass' if not fails else 'fail',
        })
    # D5 页数算式
    formula = FORMULA_RE.search(head)
    declared = HEADER_COUNT_RE.search(head)
    d5 = []
    if not formula:
        d5.append('D5-1 头部没写页数算式（N 分钟 × 页/分钟 = 页数）')
    else:
        fmin, fper, ftotal = int(formula.group(1)), float(formula.group(2)), int(formula.group(3))
        if round(fmin * fper) != ftotal:
            d5.append('D5-2 算式不自洽：%d×%s≠%d' % (fmin, fper, ftotal))
        if ftotal != len(pages):
            d5.append('D5-3 算式页数 %d ≠ 实际 %d 页' % (ftotal, len(pages)))
    if declared and int(declared.group(1)) != len(pages):
        d5.append('D5-4 头部页数 %s ≠ 实际 %d 页' % (declared.group(1), len(pages)))
    override = []
    if minutes:
        per = float(formula.group(2)) if formula else 1.0
        want = round(minutes * per)
        override.append('覆盖时长 %s 分钟 × %s 页/分钟 → 应 %d 页；现 %d 页，差 %d 页'
                        % (minutes, per, want, len(rows), want - len(rows)))
    if pages_want:
        per = float(formula.group(2)) if formula else 1.0
        need = pages_want / per if per else 0
        override.append('覆盖页数 %s 页 → 需 %s 分钟（按 %s 页/分钟）'
                        % (pages_want, round(need, 1), per))
    located = sum(1 for r in rows if r['evidence_state'] not in ('缺', '落不到', '待证'))
    return {'outline': str(outline_path), 'source': str(source_path or ''),
            'pages': rows, 'd5': d5,
            'evidence_hit': '%d/%d' % (located, len(rows)),
            'override': override,
            'verdict': 'pass' if not d5 and all(r['verdict'] == 'pass' for r in rows) else 'fail'}


def pad(s, width):
    import unicodedata
    s = str(s)
    w = sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in s)
    return s + ' ' * max(0, width - w)


def render(report):
    lines = [pad('页', 4) + pad('主张', 26) + pad('字数', 6) + pad('证据定位', 12)
             + pad('链', 6) + '判定',
             '-' * 78]
    for r in report['pages']:
        claim = r['claim'] if len(r['claim']) <= 22 else r['claim'][:21] + '…'
        lines.append(pad(r['page'], 4) + pad(claim or '缺', 26) + pad(r['chars'], 6)
                     + pad((r['evidence'] or '缺')[:10], 12)
                     + pad('齐' if r['carry'] and r['setup'] else '缺', 6)
                     + ('通过' if r['verdict'] == 'pass' else '红：' + '；'.join(r['fails'])))
    lines.append('证据命中：%s（待证单列，不算命中）' % report['evidence_hit'])
    lines.append('D5 页数算式：%s' % ('通过' if not report['d5'] else '；'.join(report['d5'])))
    for note in report.get('override') or []:
        lines.append('覆盖：%s' % note)
    lines.append('结论：%s' % ('全绿' if report['verdict'] == 'pass' else '有页判红'))
    return '\n'.join(lines)


def cmd_check(args):
    try:
        report = check(args.outline, args.source, args.minutes, args.pages)
    except (OSError, ValueError) as exc:
        return fail(str(exc))
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render(report))
    return 0 if report['verdict'] == 'pass' else 1


def cmd_repair(args):
    """点页返修：只改被点页与其相邻链，其余页字节级不动。"""
    src = Path(args.outline)
    text = src.read_text(encoding='utf-8')
    head, pages = parse(text)
    target = next((p for p in pages if p['page'] == args.page), None)
    if target is None:
        return fail('没有第 %d 页' % args.page)
    patch = json.loads(Path(args.patch).read_text(encoding='utf-8'))
    block = target['raw']
    if patch.get('title'):
        block = re.sub(r'^(#{2,4}\s*第\s*%d\s*页\s*[·:：]\s*).*$' % args.page,
                       lambda m: m.group(1) + patch['title'], block, count=1, flags=re.M)
    mapping = {'claim': '主张', 'evidence': '证据',
               'carry': '承接', 'setup': '铺垫', 'conclusion': '重点结论', 'body': '正文'}
    for key, field in mapping.items():
        if key not in patch:
            continue
        value = patch[key]
        pat = re.compile(r'(^\s*[-*]\s*%s\s*[:：]\s*).*$' % field, re.M)
        if pat.search(block):
            block = pat.sub(lambda m: m.group(1) + value, block, count=1)
        else:
            block = block.rstrip() + '\n- %s：%s\n' % (field, value)
    new_text = text.replace(target['raw'], block, 1)
    # 相邻链：下一页的「承接」跟着改（只动这一行）
    if patch.get('next_carry'):
        nxt = next((p for p in pages if p['page'] == args.page + 1), None)
        if nxt:
            nb = re.sub(r'(^\s*[-*]\s*承接\s*[:：]\s*).*$', lambda m: m.group(1) + patch['next_carry'],
                        nxt['raw'], count=1, flags=re.M)
            new_text = new_text.replace(nxt['raw'], nb, 1)
    out = Path(args.out) if args.out else src.with_name(src.stem + '-repaired.md')
    out.write_text(new_text, encoding='utf-8')
    print('✓ 点页返修落盘：%s（只动第 %d 页%s）'
          % (out, args.page, '与第 %d 页承接' % (args.page + 1) if patch.get('next_carry') else ''))
    if args.recheck:
        rep = check(str(out), args.source)
        pages = [r for r in rep['pages'] if r['page'] in (args.page, args.page + 1)]
        print(json.dumps({'rechecked_pages': pages}, ensure_ascii=False, indent=2))
        return 0 if all(p['verdict'] == 'pass' for p in pages) else 1
    return 0


def cmd_confirm(args):
    """一次确认：一张页表 + 人签项选择题；只问一次，⛔ 逐页追问。"""
    rep = check(args.outline, args.source)
    cand = json.loads(Path(args.candidates).read_text(encoding='utf-8')) if args.candidates else {'items': []}
    checked_items = []
    for item in cand.get('items') or []:
        opts = item.get('options') or []
        if len(opts) < 2 or len(opts) > 3:
            return fail('人签项「%s」候选必须 2–3 个，收到 %d 个' % (item.get('field'), len(opts)))
        graded = []
        for o in opts:
            if item['field'] == '标题':
                why = title_ok(o)
            elif item['field'] == '重点结论':
                why = conclusion_ok(o)
            else:
                why = body_ok(o, BAND_DEFAULT)
            graded.append({'text': o, 'pass': why is None, 'why': why or '过闸'})
        if not all(g['pass'] for g in graded):
            return fail('人签项「%s」有候选没过闸：%s'
                        % (item.get('field'), [g for g in graded if not g['pass']]))
        checked_items.append({'page': item.get('page'), 'field': item['field'], 'options': graded})
    chosen = {}
    if args.choose:
        for token in args.choose.split(','):
            pg, _, idx = token.partition(':')
            chosen[int(pg)] = idx.strip().upper()
        for item in checked_items:
            pg = int(item['page'])
            if pg not in chosen:
                continue
            n = {'A': 0, 'B': 1, 'C': 2}.get(chosen[pg], -1)
            if n < 0 or n >= len(item['options']):
                return fail('第 %s 页选项 %s 不存在' % (pg, chosen[pg]))
            item['chosen'] = item['options'][n]['text']
    if chosen:
        text = Path(args.outline).read_text(encoding='utf-8')
        head, pages = parse(text)
        for pg, letter in chosen.items():
            item = next((i for i in checked_items if int(i['page']) == pg), None)
            if not item or 'chosen' not in item:
                continue
            target = next((p for p in pages if p['page'] == pg), None)
            block = re.sub(r'^(#{2,4}\s*第\s*%d\s*页\s*[·:：]\s*).*$' % pg,
                           lambda m: m.group(1) + item['chosen'], target['raw'], count=1, flags=re.M)
            text = text.replace(target['raw'], block, 1)
        dest = Path(args.apply_out or Path(args.outline).with_name(Path(args.outline).stem + '-chosen.md'))
        dest.write_text(text, encoding='utf-8')
        after = check(str(dest), args.source)
        print('✓ 选择落盘：%s（重判：%s，证据命中 %s）' % (dest, after['verdict'], after['evidence_hit']))
        if after['verdict'] != 'pass':
            return fail('选择后重判仍红：%s' % [r['fails'] for r in after['pages'] if r['fails']])
    signed = bool(cand.get('signed'))
    tier = '可交' if rep['verdict'] == 'pass' and signed else ('可审' if rep['verdict'] == 'pass' else '草稿')
    out = {'tier': tier, 'verdict': rep['verdict'], 'pages': rep['pages'],
           'human_items': checked_items, 'signed': signed,
           'ask_once': '一次确认：点页返修只改被点页；不点即默认通过'}
    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print('交付档：%s' % tier)
        print('| 页 | 主张 | 证据 | 图位 | 承上启下 |')
        print('|---|---|---|---|---|')
        for r in rep['pages']:
            print('| %d | %s | %s | — | %s → %s |'
                  % (r['page'], r['claim'][:24], r['evidence'][:16], r['carry'][:12], r['setup'][:12]))
        for it in checked_items:
            print('第 %s 页 %s：%s' % (it['page'], it['field'],
                                     ' ／ '.join('%s.%s' % ('ABC'[i], o['text'])
                                                 for i, o in enumerate(it['options']))))
            if it.get('chosen'):
                print('  已选：%s' % it['chosen'])
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('check')
    p.add_argument('--outline', required=True)
    p.add_argument('--source')
    p.add_argument('--json', action='store_true')
    p.add_argument('--out')
    p.add_argument('--minutes', type=int)
    p.add_argument('--pages', type=int)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser('repair')
    p.add_argument('--outline', required=True)
    p.add_argument('--page', type=int, required=True)
    p.add_argument('--patch', required=True)
    p.add_argument('--out')
    p.add_argument('--source')
    p.add_argument('--recheck', action='store_true')
    p.set_defaults(func=cmd_repair)

    p = sub.add_parser('confirm')
    p.add_argument('--outline', required=True)
    p.add_argument('--source')
    p.add_argument('--candidates')
    p.add_argument('--json', action='store_true')
    p.add_argument('--out')
    p.add_argument('--choose', help='如 1:B,5:A')
    p.add_argument('--apply-out')
    p.set_defaults(func=cmd_confirm)

    args = ap.parse_args()
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
