#!/usr/bin/env python3
"""版式覆盖闸：拿 50 版式结构语料（ppt-studio）回放「择族规则」，量来雪亭 17 族 41 式的覆盖缺口。

判据六项，分开报，⛔ 不混成一个数（2026-11-27 第二版，外部评审 GLM-5.3-Flash 判后改）：
- **自证命中**：规则从结构签名判出族-式，且该式在 `assets/layouts/_families.json` 真实存在，规则与金标一字不差。
  自证内再分三档：**无注**（`plain`）／**接法注**（`why`，解释这条版式凭什么由本族式接住）／
  **校准注**（`override` 有、但规则现已同向——它的「同向」是判据改动后的结果，复核优先级更高）。
  ⛔ 带注不改计法：命中度量的是「当前规则与金标是否一致」，注释是元信息，不参与计数。
- **人工裁定**（`override` 且规则判向 ≠ 金标）：计入结论，**单列一项**。
  ⛔ 不许并进「自证命中」：混在一起的读数是「50/50 全覆盖」，拆开才知道其中 12 条是人压着规则过的（§2.345 报分要连口径）。
  判据是**判向不符**，与写没写注释无关——注释不改变计法，只改变复核优先级。
  `override` 条目建议带 `recheck`（一句复核条件）——缺了只告警、不拦，但清单里看得见。
- **未识别**（`rule()` 返回 None 而金标有解）：**不计命中**，单列一栏。
  旧版把它并进自证（注释写「规则偏保守，不算错」），等于把「规则没判」记成「规则判对」——实测 5 条，不是 0 条。
- **无解**：规则判不出（或签名的骨架本库没有）⇒ 这是覆盖缺口，列清单等补式，不是错。
- **误配**：① 语料标了族/式但本库没有这个式；② 族与式不配套（如写 charts 却填 process-steps）。
  两类都是硬错（exit 1）。
- **分歧**：规则判 A、金标写 B、且**没有** `override` 兜 ⇒ 只报数，不算错（规则可能偏保守）。

表的唯一正本是 `references/layout-corpus/eval-50.json`；`references/layout-corpus.md` 由 `--regen-md` 生成。

用法：
    python3 scripts/check-recipe-coverage.py                # 跑一遍，打印读数
    python3 scripts/check-recipe-coverage.py --print-only    # 只打印读数，永不 exit 1（goal_check 用）
    python3 scripts/check-recipe-coverage.py --list-gaps      # 只列无解项
    python3 scripts/check-recipe-coverage.py --json           # 机器可读
    python3 scripts/check-recipe-coverage.py --regen-md       # 按 JSON 重写 md 表
"""
import argparse
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
GOLD = BASE / 'references' / 'layout-corpus' / 'eval-50.json'
MD = BASE / 'references' / 'layout-corpus.md'
FAMILIES = BASE / 'assets' / 'layouts' / '_families.json'


def load():
    fam = json.loads(FAMILIES.read_text(encoding='utf-8'))['families']
    gold = json.loads(GOLD.read_text(encoding='utf-8'))
    return fam, gold


def rule(item):
    """择族规则：只看结构事实（槽位类型与骨架词），⛔ 不看版式名归属，也不看金标。

    顺序即优先级：目录 > 环 > 流程 > 对照 > 表 > 数 > 图 > 骨架。
    判不出的（本库没有等价骨架）返回 None —— 那是覆盖缺口，不是错。
    """
    names = {s['name'] for s in item['slots']}
    types = set(item['signature'])
    n_text = sum(1 for s in item['slots'] if s['type'] in ('text', 'list'))
    n_media = sum(1 for s in item['slots'] if s['type'] == 'media')
    if not names:
        return ('end', 'end')
    if item['name'] == 'agenda' and 'items' in names:
        return ('toc', 'toc')
    if 'chart' in types:
        return ('charts', 'chart-axis')
    if 'center' in names and 'steps' in names:
        return ('ring', 'ring-cycle')
    if 'process' in types:
        if names & {'periods', 'tasks'}:
            return ('process', 'process-gantt')
        if 'cells' in names or 'phases' in names:
            return ('process', 'process-roadmap')
        if 'steps' in names:
            return ('process', 'process-steps')
        return ('process', 'process-timeline')
    if 'ring' in names:
        return ('ring', 'ring-map')
    if names & {'ours', 'others'}:
        return ('compare', 'compare')
    if names >= {'left', 'right'}:
        return ('compare', 'compare')
    if 'table' in types and names & {'rows'}:
        return ('data', 'data-table')
    if 'kpi' in types:
        return ('data', 'data-stat')
    # 2×2 象限（SWOT／优先级）：items 四格 + highlight 点亮其中一格 ⇒ data-panels 的 layout=quadrant。
    # 判据只看「有 items 且有 highlight」两件事实；没有 highlight 的普通四列卡片仍走 text 兜底，
    # 所以这一条必须排在 `names & {'items', 'descs'}` 之前，否则永远走不到。
    if {'items', 'highlight'} <= names and types <= {'text', 'list'}:
        return ('data', 'data-panels')
    # 多栏面板／多列：骨架词是「并列的栏」，与三段式（证言带）区别在于栏自带小标题。
    # 上游这两个版式在 slots 里未必都有 items，判据只能落在命名上。
    if item['name'] == 'columns' and types <= {'text', 'list'}:
        return ('data', 'data-panels')
    if 'panels' in names and ('weights' in names or names & {'statement', 'conclusion'}):
        return ('data', 'data-panels')
    if 'center' in names and 'items' in names:
        return ('ring', 'ring-hub')
    if n_media >= 2 or 'images' in names:
        return ('image-set', 'image-set')
    if n_media == 1 and n_text >= 1:
        if 'caption' in names and not (names & {'heading', 'lead', 'side'}):
            return ('image', 'image-single')
        return ('image', 'image-split')
    if n_media == 1:
        return ('image', 'image-single')
    # 三段式（证言带 + 要点 + 结论带）：只在「纯文字/清单」且骨架不是别的形状时成立。
    # 排除表＝层级/带/树/环/多面板这些各自有骨头的词——它们带 statement 也只是「顺带写了句主句」。
    # 金字塔：只有 levels（list）＝自上而下逐层收窄的分层块，与 arch 同一骨架（层级＋色阶主次），
    # 只是排布由等宽横带改成逐层收窄，属 params 级差别，不另立式。
    # ⛔ 必须带 types == {'list'}：levels 但槽型是 text 的只是「说明型层级」，画不成块，留在缺口。
    if names == {'levels'} and types == {'list'}:
        return ('diagram', 'arch')
    # 层级树：root + children（＋root_sub）＝「根→二级→子项」，与 arch 同一骨架（层级＋色阶主次），
    # 只是排布由等宽横带改成缩进递窄，属 params 级差别。
    # ⛔ 判据只写这两条：`names & band_block` 对 tree 恒真（root/children 本来就在排除表里），
    # 拿它凑强度等于自欺；⛔ 也别按版式名判。
    # 渲染限制：children 槽型是 text，只画得出单列子项，⛔ 不许在样式里假装多分支。
    if {'root', 'children'} <= names and types <= {'text'}:
        return ('diagram', 'arch')
    band_block = {'tiers', 'sides', 'levels', 'bands', 'root', 'children', 'panels', 'arcs', 'accents',
                  'ring', 'center', 'periods', 'tasks', 'cells', 'phases'}
    has_items = ('list' in types) or bool(names & {'items', 'cards', 'points', 'problems', 'topics', 'need_cards'})
    if (types <= {'text', 'list'} and has_items and not (names & band_block)
            and (names & {'statement', 'conclusion'})):
        return ('text', 'text-band')
    # 横向色带（band=strip）：2–3 条通栏色带并列 + 主句 + 结论，仍是三段式骨架，
    # 只是中段不是卡片网格而是带。原先把 bands 关进上面的排除表，是因为「并列横带」被当成另一种骨头；
    # 它自带 statement + conclusion 两个带位，骨架就是三段式，横带只是中段参数（layouts 的 .vb-strip）。
    # ⛔ 判据必须带 statement/conclusion：只写 {'bands'} ⊆ names 会把「只有横带＋一句说明」的页也吞进来。
    if types <= {'text', 'list'} and {'bands'} <= names and (names & {'statement', 'conclusion'}):
        return ('text', 'text-band')
    # 参考文献清单：单槽 refs（list）＝编号文献列表，没有主句也没有结论带。
    # 它落在 text 族的要点式（写 slite 时用 ref 参数：编号、悬挂缩进、>8 条分两栏）。
    # ⛔ 别判 quote：quote 要 n_text==1 且槽名是 text，refs 不在其中。
    if names == {'refs'} and types == {'list'} and len(item['slots']) == 1:
        return ('text', 'text')
    if names & {'items', 'descs'}:
        return ('toc', 'toc') if item['name'] == 'agenda' else ('text', 'text')
    if names & {'panels'}:
        return ('split', 'split') if 'arrows' in names else None
    if n_text == 1 and len(item['slots']) == 1:
        return ('quote', 'quote') if 'text' in names else ('text', 'text')
    return None


def read_out(fam, gold):
    """读数：自证（分三档）／人工裁定／未识别／无解／误配／分歧，分开算，⛔ 不混成一个数。

    md 抬头、--json、终端打印都从这里取——两处各算一遍迟早走岔（2026-11-27 就撞上：
    `--regen-md` 只重写表与无解清单，抬头那段手写的「命中 43/50、无解 7」一直是旧的）。

    **2026-11-27 第二版（用户「全批」，外部评审 GLM-5.3-Flash 判）**：把两件事从自证里摘出来：
    - **未识别**：`rule()` 返回 None 而金标有解。旧版把它计进自证（注释写「规则偏保守，不算错」），
      等于把「规则根本没判」记成「规则判对了」——实测 5 条（L03 L25 L41 L42 L43），不是 0 条。
    - **带注自证**：规则与金标一致、但该条写着人注的，单列档位（接法注 `why`／校准注 `override`），
      计命中但⛔ 不抵掉它曾被人工干预这个事实（校准过的自证，复核优先级更高）。
    `why` = 接法说明（这条版式凭什么由本族式接住）；`override` = 改判说明（人把规则判向／原金标压过），
    一字段两义时判决逻辑只能靠读文本猜，故按 GLM 判拆分。
    """
    plain = why_note = calibrated = manual = unrec = gap = hard = soft = 0
    gap_list, soft_list, manual_list, unrec_list, no_recheck, note_list = [], [], [], [], [], []
    for it in gold['layouts']:
        ef, es = it.get('expect_family'), it.get('expect_style')
        # 硬错 ①②：金标自己不自洽（族不存在、式不在该族）
        if ef is not None:
            if ef not in fam or es not in (fam.get(ef, {}).get('styles') or []):
                hard += 1
                print(f'✗ L{it["id"]} {it["name"]}：金标写 {ef}/{es}，本库没有这个族或这个式')
                continue
        r = rule(it)
        ov, why = it.get('override'), it.get('why')
        if ef is None:
            if ov or why:
                gap += 1  # 人工判过「本库无此骨架」，理由写在 override/why；规则判出什么都按缺口记
                gap_list.append(it)
            elif r is not None:
                soft += 1
                soft_list.append((it['name'], '金标无解', f'规则判 {r[0]}/{r[1]}'))
            else:
                gap += 1
                gap_list.append(it)
            continue
        if r is None:
            # 旧版计自证；改判「未识别」——规则没判，不能算规则判对
            unrec += 1
            unrec_list.append(it)
            continue
        if r != (ef, es):
            if ov:
                # 人工裁定：计入结论但单列，⛔ 不并进自证命中
                manual += 1
                manual_list.append({'id': it['id'], 'name': it['name'],
                                    'gold': f'{ef}/{es}', 'rule': f'{r[0]}/{r[1]}',
                                    'reason': (ov.get('reason') if isinstance(ov, dict) else str(ov)) or '',
                                    'prev': (ov.get('prev') if isinstance(ov, dict) else ''),
                                    'recheck': it.get('recheck')})
                if not it.get('recheck'):
                    no_recheck.append(it['name'])
            else:
                soft += 1
                soft_list.append((it['name'], f'金标 {ef}/{es}', f'规则 {r[0]}/{r[1]}'))
            continue
        # 规则与金标一字不差：分三档，⛔ 不因「有注」而改计法
        if ov:
            calibrated += 1
            note_list.append({'id': it['id'], 'name': it['name'], 'kind': '校准注',
                              'text': (ov.get('reason') if isinstance(ov, dict) else str(ov)) or ''})
        elif why:
            why_note += 1
            note_list.append({'id': it['id'], 'name': it['name'], 'kind': '接法注', 'text': why})
        else:
            plain += 1
    hit = plain + why_note + calibrated
    return {'n': gold['n'], 'hit': hit, 'plain': plain, 'why_note': why_note,
            'calibrated': calibrated, 'manual': manual, 'unrecognized': unrec,
            'gap': gap, 'hard_mismatch': hard, 'soft_diff': soft,
            'gaps': [g['name'] for g in gap_list], 'soft_list': soft_list,
            'manual_list': manual_list, 'unrec_list': [u['name'] for u in unrec_list],
            'note_list': note_list, 'no_recheck': no_recheck}


def _set_line(text, prefix, new):
    """把以 prefix 开头的那一行整体换掉；找不到只告警、⛔ 不凭空插行。"""
    out, done = [], False
    for ln in text.split('\n'):
        if not done and ln.startswith(prefix):
            out.append(new)
            done = True
        else:
            out.append(ln)
    if not done:
        print(f'⚠ md 里没有以「{prefix}」开头的行，跳过：{new[:40]}…', file=sys.stderr)
    return '\n'.join(out)


def _set_block(text, start_mark, end_mark, new):
    """把 [start_mark, end_mark) 之间的整段（含折行）换掉；任一端找不到只告警。"""
    i = text.find(start_mark)
    j = text.find(end_mark, i + 1) if i >= 0 else -1
    if i < 0 or j < 0:
        print(f'⚠ md 里找不到「{start_mark}」…「{end_mark}」这一段，跳过', file=sys.stderr)
        return text
    return text[:i] + new + text[j:]


def regen_md(fam, gold):
    """本表的唯一正本是 eval-50.json；⛔ 别手改表，改 JSON 后跑 --regen-md。

    上游版式名一律写成 `up:<名>`：梁架闸 L4 反的是「把旧 stem 当版式名用」，
    裸写 `bullets`/`timeline` 会被它判成复活旧名（2026-11-26 首轮就是这么红的 3 条）。

    抬头（读数 / 族式数 / 无解那句）与「怎么用」第 2 条也一并按读数重写：
    只重写表、抬头留手写数字，读数一走动 md 就是自相矛盾的（坏过一次，别再来）。
    """
    res = read_out(fam, gold)
    rows = ['| # | 版式（`up:` ＝上游 ppt-studio 名，不是本库 stem） | 槽位 | 图:文 | 层 | 结 | 号 | 注 | 映射 |',
            '|---|------|------|-------|----|----|----|----|------|']
    for it in gold['layouts']:
        slots = ' '.join(f"`{s['name']}:{s['type']}`" for s in it['slots']) or '（无内容槽）'
        m = f"`{it['expect_family']}/{it['expect_style']}`" if it['expect_family'] else '— 无解'
        rows.append(f"| {it['id'][1:]} | `up:{it['name']}` | {slots} | {it['media_ratio']} | {it['depth']} | "
                    f"{'✓' if it['has_conclusion'] else '—'} | {'✓' if it['has_number'] else '—'} | "
                    f"{'✓' if it['has_source'] else '—'} | {m} |")
    gaps = [it for it in gold['layouts'] if not it['expect_family']]
    body = MD.read_text(encoding='utf-8')
    head = body.split('| # | 版式')[0]
    if '\n## 怎么用' in body:
        how = '\n## 怎么用' + body.split('\n## 怎么用', 1)[1]
    else:
        how = ''
    # 抬头：读数、无解那句、族式数——全部按这次读数写，⛔ 不手写数字
    head = _set_line(head, '**读数**',
                     f'**读数**（`python3 scripts/check-recipe-coverage.py`）：'
                     f'命中 {res["hit"] + res["manual"]}/{res["n"]}'
                     f'（自证 {res["hit"]} ＝ 无注 {res["plain"]} ＋ 接法注 {res["why_note"]} '
                     f'＋ 校准注 {res["calibrated"]}；人工裁定 {res["manual"]}）、'
                     f'未识别 {res["unrecognized"]}、无解 {res["gap"]}、'
                     f'误配 {res["hard_mismatch"]}、分歧 {res["soft_diff"]}。')
    if res['gap']:
        head = _set_line(head, '无解',
                         f'无解那 {res["gap"]} 条是**该补的式**，不是错；缺口清单见文末。')
    elif res['manual'] or res['unrecognized']:
        head = _set_line(head, '无解',
                         f'无解 0 条，但 {res["n"]} 条里**只有 {res["hit"]} 条是规则自证**：'
                         f'{res["manual"]} 条人工裁定（规则判向与金标不符，人压过规则）、'
                         f'{res["unrecognized"]} 条未识别（规则压根没判出，靠人给了金标）。'
                         '⛔ 报「50/50 全覆盖」时要把这两句带上。')
    else:
        head = _set_line(head, '无解',
                         f'无解 0 条：{res["n"]} 条版式全部由规则自证接住。⛔ 再出现「无解」就是新缺口，'
                         '先怀疑判据漏了一条，别急着加式。')
    fam_n = len(fam)
    style_n = sum(len(v.get('styles') or []) for v in fam.values())
    head = _set_line(head, '- **映射**',
                     f'- **映射**：来雪亭 {fam_n} 族 {style_n} 式落点；`— 无解` 表示本库没有等价骨架。')
    # 怎么用 第 2 条：无解清单变了，这条的括注也得跟着变（原文是两行折行，整段换）
    if res['gap']:
        item2 = ('2. **补式顺序**：先补被 3 条以上无解项指向的骨架（当前无解 %d 条：%s）。\n'
                 % (res['gap'], '、'.join(f'`{n}`' for n in res['gaps'][:8])))
    else:
        item2 = ('2. **补式顺序**：当前无解 0，暂无该补的式；新缺口出现后先看它被几条无解项指向，'
                 '再决定补式还是补判据。\n')
    how = _set_block(how, '2. **补式顺序**', '3. **别抄视觉**', item2)
    def _gap_reason(it):
        ov, why = it.get('override'), it.get('why')
        if isinstance(ov, dict):
            return ov.get('reason') or '人判过本库无此骨架'
        return ov or why or '规则判不出等价骨架'
    gap_txt = ('\n'.join(f"- `up:{it['name']}`：{_gap_reason(it)}" for it in gaps)
               if gaps else '（无。50 条版式都有结论——这一节留着，下一个缺口一出现就看得见。）')
    if res['manual_list']:
        lines = []
        for m in res['manual_list']:
            first = (m.get('reason') or '').split('。')[0]
            first = first if len(first) <= 90 else first[:90] + '…'
            re_, note = m.get('recheck'), ('' if m.get('recheck') else '｜⚠ 无复核条件')
            prev = f"（改前规则判 `{m['prev']}`）" if m.get('prev') else ''
            lines.append(f"- `up:{m['name']}`（{m['id']}）：金标 `{m['gold']}` vs 规则 `{m['rule']}`"
                         f"{prev} — {first}{('｜' + re_) if re_ else note}")
        manual_txt = ('\n## 人工裁定清单（%d）：规则判向与金标不符，人压过规则\n\n'
                      '**判据是「规则判向 ≠ 金标」，与写没写注释无关**：写过注释但规则同向的 3 条'
                      '（`columns`／`panels`／`references`）**不在此清单**，它们是自证里的带注档（见下节）。'
                      '⛔ 也别反读成「凡写注释就豁免」——注释不改变计法，只改变复核优先级。\n\n'
                      '新增裁定必须带 `recheck`（一句复核条件）；缺了只告警，但在这里看得见。\n\n'
                      % res['manual'] + '\n'.join(lines))
    else:
        manual_txt = '\n## 人工裁定清单（0）\n\n（无。没有一条需要人压过规则。）'

    if res['unrec_list']:
        unrec_txt = ('\n## 未识别清单（%d）：规则压根没判出，靠人给了金标\n\n' % res['unrecognized']
                     + '\n'.join(f'- `up:{n}`' for n in res['unrec_list'])
                     + '\n\n⛔ 这一栏**不计命中**（旧版把它并进自证，等于把「没判」记成「判对」）。')
    else:
        unrec_txt = '\n## 未识别清单（0）\n\n（无。规则对每条有解的版式都给出了判向。）'

    if res['note_list']:
        note_lines = [f"- `up:{n['name']}`（{n['id']}）· {n['kind']}：{(n['text'] or '').split('。')[0][:90]}"
                      for n in res['note_list']]
        note_txt = ('\n## 自证带注（%d）：规则同向，但人留过注\n\n'
                    '计命中、⛔ 不并进裁定；「校准注」表示这条的规则同向是判据改动后的结果，'
                    '复核优先级高于无注自证。\n\n' % len(res['note_list']) + '\n'.join(note_lines))
    else:
        note_txt = ''
    tail = ('\n## 无解清单（%d）：这些骨架本库还没有\n\n' % len(gaps)
            + gap_txt + '\n' + manual_txt + '\n' + unrec_txt + '\n' + note_txt + '\n' + how)
    MD.write_text(head + '\n'.join(rows) + tail, encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--print-only', action='store_true', help='只打印读数，退出码恒 0（goal_check 用）')
    ap.add_argument('--list-gaps', action='store_true')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--regen-md', action='store_true', help='按 eval-50.json 重写 references/layout-corpus.md 表')
    a = ap.parse_args()

    fam, gold = load()
    assert gold['n'] == len(gold['layouts']) == 50, f'语料不是 50 行：{gold["n"]} / {len(gold["layouts"])}'
    if a.regen_md:
        regen_md(fam, gold)
        print(f'已按 eval-50.json 重写 {MD.relative_to(BASE)}')
        return 0

    res = read_out(fam, gold)
    if a.json:
        res = {k: v for k, v in res.items()
               if k not in ('soft_list', 'manual_list', 'no_recheck', 'note_list')}
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(f'命中 {res["hit"] + res["manual"]}/{res["n"]}'
              f'（自证 {res["hit"]} ＝ 无注 {res["plain"]} ＋ 接法注 {res["why_note"]} '
              f'＋ 校准注 {res["calibrated"]}；人工裁定 {res["manual"]}）、'
              f'未识别 {res["unrecognized"]}、无解 {res["gap"]}、'
              f'误配 {res["hard_mismatch"]}、分歧 {res["soft_diff"]}')
        if res['manual']:
            print('人工裁定（规则判向 ≠ 金标，人压过规则，⛔ 不是自证）：'
                  + '、'.join(m['name'] for m in res['manual_list']))
        if res['unrecognized']:
            print(f'未识别（规则没判出、靠人给金标，⛔ 不计命中）：'
                  + '、'.join(res['unrec_list']))
        if res['note_list']:
            print('自证带注（规则同向，人留过注）：'
                  + '、'.join(f"{n['name']}·{n['kind']}" for n in res['note_list']))
        if res['no_recheck']:
            print(f'⚠ {len(res["no_recheck"])} 条裁定没有 recheck（复核条件）：'
                  + '、'.join(res['no_recheck']))
        if a.list_gaps or res['gap']:
            print('无解项（该补的式）：' + ('、'.join(res['gaps']) if res['gaps'] else '无'))
        for n, a_, b_ in res['soft_list']:
            print(f'· 分歧 {n}：{a_} vs {b_}')
    if a.print_only:
        return 0
    return 1 if res['hard_mismatch'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
