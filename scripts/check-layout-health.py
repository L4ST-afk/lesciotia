#!/usr/bin/env python3
"""版面健康闸（L2 栅格与对齐／L3 层级与节奏）：逐页给读数，⛔ 不给总分、不给形容词。

为什么要这一支（2026-12-02，61201LO）：
  「好看」判不了，但「有没有病」能判。既有 check-fit 只量「装不装得下」，
  check-density（61201LM 卡）量 L1 版面病理；本闸补 L2／L3：
  元素左基线聚成几列、同列间距散不散、视觉重心偏没偏、越没越栅格、
  同页几层、最大最小字号比、跨页版式重复率、章节节奏是否单调。

三层分工（⛔ 不重造 L1）：
  L1 版面病理 —— 优先调既有 `check-density.py`（存在即用它的数）；
                 该闸尚未到场时，本闸按同一份口径（覆盖率／最小字号／字号档／
                 主边距／字数）内置兜底，并在输出里标 `l1_source=builtin`，
                 ⛔ 不冒充「已复用」。
  L2 栅格与对齐 —— 本闸。
  L3 层级与节奏 —— 本闸。

用法：
  python3 scripts/check-layout-health.py assets/layouts/text.html
  python3 scripts/check-layout-health.py examples/pptx/geo-fixture.pptx --json
  python3 scripts/check-layout-health.py --model page-model.json --json   # 离线／测试用
  python3 scripts/check-layout-health.py deck.html --warn-only            # 只读数不判红

退出码：0 全绿；1 有页判红；2 输入不可读／入口不支持（会说明依赖哪张卡）；3 环境类（Chrome 没回话）。
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

# 阈值是首版经验值（卡上允许在 evidence 里按真件校准一次并写理由）。
TH = {
    'columns_max': 4,          # 跨列数：超过就是栅格散了
    'spacing_cv_max': 0.35,    # 同列间距变异系数
    'centroid_max': 0.12,      # 重心偏移／对角线
    'levels_max': 3,           # 同页层级数
    'size_ratio_max': 6.0,     # 最大:最小字号
    'repeat_max': 0.40,        # 跨页版式重复率
    'coverage_min': 0.15,
    'coverage_max': 0.70,
    'min_font_pt': 9.0,
    'margin_min': 0.04,
    'margin_max': 0.10,
    'side_whitespace_max': 0.18,
    'offgrid_max': 2,
}

PROBE = r"""
<script>
addEventListener('load', async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  await sleep(150);
  const pages = [];
  const secs = document.querySelectorAll('.deck > section.slide, .deck > .slide, body.single > .deck > section');
  secs.forEach((sl, pi) => {
    const st0 = getComputedStyle(sl);
    if (st0.display === 'none' || st0.visibility === 'hidden') return;  // 并页后被隐藏的源页不算一页
    const R = sl.getBoundingClientRect();
    if (R.width < 2 || R.height < 2) return;
    const els = [];
    const cs = getComputedStyle(sl);
    // 只量「带字的」「图」「矢量」：满幅底图与纯装饰色块本来该出血，单列但别当内容
    sl.querySelectorAll(':scope > *').forEach((el, ci) => {
      if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE') return;
      const r = el.getBoundingClientRect();
      const text = (el.innerText || '').replace(/\s+/g, ' ').trim();
      const hasText = text.length > 0 && !el.querySelector('script,style');
      const isImg = el.tagName === 'IMG' || el.tagName === 'SVG' || el.tagName === 'PICTURE';
      if (!hasText && !isImg) return;
      if (r.width < 2 || r.height < 2) return;
      const st = getComputedStyle(el);
      let fs = parseFloat(st.fontSize) || 0;
      // 取块内最大字号当这一块的「层级读数」
      if (hasText) {
        el.querySelectorAll('*').forEach(c => {
          const f = parseFloat(getComputedStyle(c).fontSize) || 0;
          if (f > fs) fs = f;
        });
      }
      els.push({
        id: 'p' + (pi + 1) + 'c' + (ci + 1),
        kind: isImg ? 'image' : 'text',
        tag: el.tagName.toLowerCase(),
        cls: (el.className || '').toString().slice(0, 80),
        x: +(r.left - R.left).toFixed(2),
        y: +(r.top - R.top).toFixed(2),
        w: +r.width.toFixed(2),
        h: +r.height.toFixed(2),
        font_pt: +(fs * 72 / 96).toFixed(2),
        leaf: !el.querySelector('h1,h2,h3,h4,h5,h6,p,li,span,a,strong,em'),
        text: text.slice(0, 400)
      });
    });
    pages.push({
      index: pi + 1,
      title: sl.getAttribute('data-title') || (sl.querySelector('h1,h2,h3') || {}).innerText || '',
      style: sl.getAttribute('data-style') || '',
      canvas: {w: +R.width.toFixed(2), h: +R.height.toFixed(2)},
      elements: els
    });
  });
  const node = document.createElement('script');
  node.type = 'application/json';
  node.id = 'lh-report';
  node.textContent = JSON.stringify({canvas: pages[0] ? pages[0].canvas : {w: 0, h: 0}, pages: pages});
  document.body.appendChild(node);
});
</script>
"""


# ───────────────────────── 取数：HTML ─────────────────────────
def _chrome_dump(path: Path) -> str:
    """起临时只读服务，请求 html 时注入探针，其余文件原样吐（与 check-fit 同法）。"""
    if not os.path.exists(CHROME):
        raise RuntimeError('找不到 Chrome：%s；这一支只能靠真浏览器量' % CHROME)
    import http.server
    import socketserver
    import threading

    ext = {}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, p):
            rel = p.lstrip('/').split('?')[0].split('#')[0]
            if rel in ext:
                return ext[rel]
            return str(ROOT / rel)

        def do_GET(self):
            p = self.translate_path(self.path)
            if p.endswith('.html'):
                body = Path(p).read_text(encoding='utf-8')
                body = body.replace('</head>', PROBE + '</head>', 1) if '</head>' in body else body + PROBE
                raw = body.encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            return super().do_GET()

        def log_message(self, *a):
            pass

    httpd = socketserver.TCPServer(('127.0.0.1', 0), Handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        ap = path.resolve()
        if ap.is_relative_to(ROOT):
            rel = str(ap.relative_to(ROOT)).replace(os.sep, '/')
        else:
            rel = '__ext/' + urllib.parse.quote(ap.name)
            ext[rel] = str(ap)
        url = 'http://127.0.0.1:%d/%s' % (port, rel)
        cmd = [CHROME, '--headless', '--disable-gpu', '--no-sandbox',
               '--allow-file-access-from-files', '--virtual-time-budget=6000',
               '--window-size=1920,1080', '--dump-dom', url]
        last = ''
        for _ in range(2):
            try:
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            except subprocess.TimeoutExpired:
                last = 'Chrome 无回话（120 s）'
                continue
            if p.stdout:
                return p.stdout
            last = (p.stderr or '').strip()[-200:]
        raise RuntimeError('Chrome 取不到 DOM：%s' % last)
    finally:
        httpd.shutdown()


def model_from_html(path: Path) -> dict:
    dom = _chrome_dump(path)
    m = re.search(r'<script type="application/json" id="lh-report">(.*?)</script>', dom, re.S)
    if not m:
        raise RuntimeError('页面里没拿到 lh-report（页面没跑起来？）')
    txt = m.group(1).replace('&quot;', '"').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    data = json.loads(txt)
    data['source'] = str(path)
    data['format'] = 'html'
    return data


# ───────────────────────── 取数：PPTX ─────────────────────────
def model_from_pptx(path: Path) -> dict:
    from pptx import Presentation
    from pptx.util import Emu

    prs = Presentation(str(path))
    W, H = float(prs.slide_width), float(prs.slide_height)
    to_pt = 72.0 / 914400.0
    pages = []
    for pi, slide in enumerate(prs.slides, 1):
        els = []
        for si, sh in enumerate(slide.shapes, 1):
            if sh.left is None or sh.top is None or sh.width is None or sh.height is None:
                continue
            kind = 'image' if sh.shape_type == 13 else 'text'
            text = ''
            font_pt = 0.0
            if sh.has_text_frame:
                text = ' '.join(p.text for p in sh.text_frame.paragraphs).strip()
                sizes = [r.font.size.pt for p in sh.text_frame.paragraphs for r in p.runs
                         if r.font.size is not None]
                if sizes:
                    font_pt = max(sizes)
                else:
                    font_pt = 18.0
            if not text and kind == 'text':
                continue
            els.append({
                'id': 'p%ds%d' % (pi, si),
                'kind': kind,
                'tag': 'shape',
                'x': float(sh.left) * to_pt,
                'y': float(sh.top) * to_pt,
                'w': float(sh.width) * to_pt,
                'h': float(sh.height) * to_pt,
                'font_pt': round(font_pt, 2),
                'text': text[:400],
            })
        title = ''
        if slide.shapes.title is not None and slide.shapes.title.has_text_frame:
            title = slide.shapes.title.text_frame.text.strip()
        pages.append({
            'index': pi, 'title': title, 'style': '',
            'canvas': {'w': W * to_pt, 'h': H * to_pt},
            'elements': els,
        })
    return {'canvas': pages[0]['canvas'] if pages else {'w': 0, 'h': 0},
            'pages': pages, 'source': str(path), 'format': 'pptx'}


# ───────────────────────── L1（优先复用既有 density 闸）─────────────────────────
def _l1_builtin(model: dict) -> dict:
    """按底线九同一份口径算 L1 五件；标 builtin，⛔ 冒充 check-density 的读数。"""
    out = {'source': 'builtin', 'pages': []}
    W = model['canvas']['w'] or 1
    H = model['canvas']['h'] or 1
    for pg in model['pages']:
        cw = pg['canvas']['w'] or W
        ch = pg['canvas']['h'] or H
        els = pg['elements']
        grid = [[0] * 60 for _ in range(40)]
        for e in els:
            x0 = max(0, min(59, int(e['x'] / cw * 60)))
            x1 = max(0, min(60, int((e['x'] + e['w']) / cw * 60)))
            y0 = max(0, min(39, int(e['y'] / ch * 40)))
            y1 = max(0, min(40, int((e['y'] + e['h']) / ch * 40)))
            for yy in range(y0, y1):
                row = grid[yy]
                for xx in range(x0, x1):
                    row[xx] = 1
        covered = sum(sum(row) for row in grid)
        coverage = covered / (60 * 40)
        fonts = [e['font_pt'] for e in els if e['kind'] == 'text' and e['font_pt'] > 0]
        min_font = min(fonts) if fonts else 0
        tiers = sorted({round(f, 1) for f in fonts})
        ratios = [round(tiers[i + 1] / tiers[i], 3) for i in range(len(tiers) - 1) if tiers[i] > 0]
        bbox = _bbox(els)
        chars = sum(len(e['text']) for e in els if e['kind'] == 'text')
        margin = (min(bbox[0] / cw, (cw - bbox[0] - bbox[2]) / cw,
                      bbox[1] / ch, (ch - bbox[1] - bbox[3]) / ch) if (els and chars > 0) else None)
        out['pages'].append({
            'page': pg['index'], 'coverage': round(coverage, 4),
            'min_font_pt': round(min_font, 2), 'font_tiers': len(tiers),
            'adjacent_ratio_min': round(min(ratios), 3) if ratios else None,
            'margin_share': (round(margin, 4) if margin is not None else None), 'chars': chars,
        })
    return out


def _l1_via_density_gate(path: Path) -> dict | None:
    """既有密度闸在场就直接拿它的数（⛔ 不重造）。"""
    gate = Path(__file__).with_name('check-density.py')
    if not gate.is_file():
        return None
    try:
        p = subprocess.run([sys.executable, str(gate), str(path), '--json'],
                           capture_output=True, text=True, timeout=180)
        data = json.loads(p.stdout)
        data['source'] = 'check-density.py'
        return data
    except Exception:
        return None


# ───────────────────────── L2／L3 ─────────────────────────
def _bbox(els):
    if not els:
        return (0, 0, 0, 0)
    x0 = min(e['x'] for e in els)
    y0 = min(e['y'] for e in els)
    x1 = max(e['x'] + e['w'] for e in els)
    y1 = max(e['y'] + e['h'] for e in els)
    return (x0, y0, x1 - x0, y1 - y0)


def _stdev(vals):
    if len(vals) < 2:
        return 0.0
    m = sum(vals) / len(vals)
    return math.sqrt(sum((v - m) ** 2 for v in vals) / (len(vals) - 1))


def l2_metrics(pg):
    els = pg['elements']
    cw = pg['canvas']['w'] or 1
    ch = pg['canvas']['h'] or 1
    tol = cw * 0.02
    lefts = sorted(e['x'] for e in els)
    columns = []
    for x in lefts:
        if not columns or abs(x - columns[-1]) > tol:
            columns.append(x)
    # 同列间距：按列分组后看纵向 gap 的变异
    cvs = []
    for cx in columns:
        col = sorted([e for e in els if abs(e['x'] - cx) <= tol], key=lambda e: e['y'])
        gaps = [col[i + 1]['y'] - (col[i]['y'] + col[i]['h']) for i in range(len(col) - 1)]
        gaps = [g for g in gaps if g >= 0]
        if len(gaps) >= 2:
            mean = sum(gaps) / len(gaps)
            cvs.append(_stdev(gaps) / mean if mean > 0.5 else 0.0)
    spacing_cv = max(cvs) if cvs else 0.0
    bbox = _bbox(els)
    cx = bbox[0] + bbox[2] / 2
    cy = bbox[1] + bbox[3] / 2
    offset = math.hypot(cx - cw / 2, cy - ch / 2) / math.hypot(cw, ch)
    # 越栅格：左／上边不在 8% 栅格线附近（容差 1.5%）
    grid = [i / 12.5 for i in range(13)]  # 0,8,16,…,96%
    off = 0
    for e in els:
        lx = e['x'] / cw
        ty = e['y'] / ch
        if min(abs(lx - g) for g in grid) > 0.015 and e['w'] < cw * 0.9:
            off += 1
    return {
        'columns': len(columns),
        'spacing_cv': round(spacing_cv, 4),
        'centroid_offset': round(offset, 4),
        'offgrid': off,
    }


def l3_metrics(pg, signatures):
    fonts = sorted({round(e['font_pt'], 1) for e in pg['elements']
                    if e['kind'] == 'text' and e['font_pt'] > 0})
    levels = len(fonts)
    ratio = round(fonts[-1] / fonts[0], 3) if len(fonts) >= 2 and fonts[0] > 0 else 1.0
    sig = '|'.join(sorted('%s:%d:%d:%d' % (e['kind'], round(e['x'] / max(pg['canvas']['w'], 1) * 8),
                                           round(e['y'] / max(pg['canvas']['h'], 1) * 8),
                                           round(e['w'] / max(pg['canvas']['w'], 1) * 8))
                          for e in pg['elements']))
    repeated = sig in signatures
    signatures.add(sig)
    return {'levels': levels, 'size_ratio': ratio, 'signature': sig, 'repeated': repeated}


def _rhythm(pages):
    """章节节奏：section 页的序号是否单调递增、且夹在封面与结尾之间。"""
    kinds = []
    for pg in pages:
        st = (pg.get('style') or '').lower()
        if 'cover' in st or pg['index'] == 1:
            kinds.append('cover')
        elif 'section' in st:
            kinds.append('section')
        elif 'end' in st:
            kinds.append('end')
        else:
            kinds.append('body')
    sec_idx = [i for i, k in enumerate(kinds) if k == 'section']
    monotonic = all(sec_idx[i] < sec_idx[i + 1] for i in range(len(sec_idx) - 1))
    return {'kinds': kinds, 'section_indices': sec_idx, 'monotonic': monotonic,
            'ok': monotonic and (not sec_idx or (sec_idx[0] > 0 and sec_idx[-1] < len(kinds) - 1))}


def analyse(model, l1=None):
    pages = model['pages']
    sigs = set()
    rows = []
    for pg in pages:
        m2 = l2_metrics(pg)
        m3 = l3_metrics(pg, sigs)
        rows.append({
            'page': pg['index'], 'title': pg.get('title', ''),
            **m2, 'levels': m3['levels'], 'size_ratio': m3['size_ratio'],
            'repeated': m3['repeated'],
        })
    total = len(rows) or 1
    repeat_rate = sum(1 for r in rows if r['repeated']) / total
    rhythm = _rhythm(pages)
    for r in rows:
        r['repeat_rate'] = round(repeat_rate, 4)
        r['verdict'] = _verdict(r, rhythm)
    return {
        'format': model.get('format', ''),
        'source': model.get('source', ''),
        'canvas': model['canvas'],
        'l1': l1 or {},
        'pages': rows,
        'repeat_rate': round(repeat_rate, 4),
        'rhythm': rhythm,
        'thresholds': TH,
        'verdict': 'pass' if all(r['verdict'] == 'pass' for r in rows) and rhythm['ok'] else 'fail',
    }


def _verdict(r, rhythm):
    bad = []
    if r['columns'] > TH['columns_max']:
        bad.append('L2-1 跨列数 %d>%d' % (r['columns'], TH['columns_max']))
    if r['spacing_cv'] > TH['spacing_cv_max']:
        bad.append('L2-2 间距方差 %.2f>%.2f' % (r['spacing_cv'], TH['spacing_cv_max']))
    if r['centroid_offset'] > TH['centroid_max']:
        bad.append('L2-3 重心偏移 %.2f>%.2f' % (r['centroid_offset'], TH['centroid_max']))
    if r['offgrid'] > TH['offgrid_max']:
        bad.append('L2-4 越栅格元素 %d>%d' % (r['offgrid'], TH['offgrid_max']))
    if r['levels'] > TH['levels_max']:
        bad.append('L3-1 层级数 %d>%d' % (r['levels'], TH['levels_max']))
    if r['size_ratio'] > TH['size_ratio_max']:
        bad.append('L3-2 字号比 %.1f>%.1f' % (r['size_ratio'], TH['size_ratio_max']))
    return 'pass' if not bad else 'fail'


def _verdict_detail(r):
    """给 result.md 用的逐页判据行（同上，不重复算）。"""
    bad = []
    if r['columns'] > TH['columns_max']:
        bad.append('L2-1')
    if r['spacing_cv'] > TH['spacing_cv_max']:
        bad.append('L2-2')
    if r['centroid_offset'] > TH['centroid_max']:
        bad.append('L2-3')
    if r['offgrid'] > TH['offgrid_max']:
        bad.append('L2-4')
    if r['levels'] > TH['levels_max']:
        bad.append('L3-1')
    if r['size_ratio'] > TH['size_ratio_max']:
        bad.append('L3-2')
    return '、'.join(bad)


def table(report):
    head = '%-4s %-6s %-8s %-8s %-6s %-6s %-8s %-6s %-8s' % (
        '页号', '跨列数', '间距方差', '重心偏移', '层级数', '字号比', '重复率', '越栅格', '判定')
    lines = [head, '-' * 70]
    for r in report['pages']:
        lines.append('%-4d %-6d %-8.3f %-8.3f %-6d %-6.2f %-8.2f %-6d %s' % (
            r['page'], r['columns'], r['spacing_cv'], r['centroid_offset'],
            r['levels'], r['size_ratio'], r['repeat_rate'], r['offgrid'],
            '通过' if r['verdict'] == 'pass' else '红（%s）' % _verdict_detail(r)))
    if report['l1'].get('pages'):
        lines.append('L1 来源：%s' % report['l1'].get('source'))
        for p in report['l1']['pages']:
            lines.append('  L1 第%2d页 覆盖 %.0f%% · 最小字号 %.1fpt · 字号档 %d · 主边距 %.1f%% · 字数 %d' % (
                p.get('page', 0), (p.get('coverage') or 0) * 100, p.get('min_font_pt') or 0,
                p.get('font_tiers') or 0, (p.get('margin_share') or 0) * 100, p.get('chars') or 0))
    lines.append('节奏：%s（section 页 %s）' % ('单调' if report['rhythm']['ok'] else '不单调',
                                              report['rhythm']['section_indices'] or '无'))
    lines.append('结论：%s' % ('全绿' if report['verdict'] == 'pass' else '有页判红'))
    return '\n'.join(lines)


def build_report(path: Path) -> dict:
    ext = path.suffix.lower()
    if ext in ('.html', '.htm'):
        model = model_from_html(path)
        l1 = _l1_via_density_gate(path) or _l1_builtin(model)
    elif ext == '.pptx':
        model = model_from_pptx(path)
        l1 = _l1_builtin(model)
    elif ext in ('.png', '.jpg', '.jpeg', '.pdf'):
        raise NotImplementedError(
            '入口暂不支持：%s。截图／PDF 要先有「结构重建双入口」卡的抽取层（61201LM 那条线），'
            '本闸不假装能读图——⛔ 拿 OCR 结果冒充版面读数。' % ext)
    else:
        raise NotImplementedError('入口不认识：%s（只收 .html／.htm／.pptx）' % ext)
    return analyse(model, l1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file', nargs='?')
    ap.add_argument('--model', help='离线页面模型 JSON（测试／无浏览器时用）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--out', help='把 JSON 报告也写一份到指定路径')
    ap.add_argument('--warn-only', action='store_true', help='只出读数，不判红（退出码恒 0）')
    args = ap.parse_args()

    if args.model:
        model = json.loads(Path(args.model).read_text(encoding='utf-8'))
        report = analyse(model, _l1_builtin(model))
    elif args.file:
        path = Path(args.file)
        if not path.is_file():
            print('✗ 文件不存在：%s' % path, file=sys.stderr)
            return 2
        try:
            report = build_report(path)
        except NotImplementedError as exc:
            print('✗ %s' % exc, file=sys.stderr)
            return 2
        except RuntimeError as exc:
            print('✗ 环境类：%s' % exc, file=sys.stderr)
            return 3
    else:
        print('用法：check-layout-health.py <deck.html|deck.pptx> [--json] 或 --model <json>', file=sys.stderr)
        return 2

    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(table(report))
    if args.warn_only:
        return 0
    return 0 if report['verdict'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
