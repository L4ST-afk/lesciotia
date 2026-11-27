#!/usr/bin/env python3
"""cache-report.py — 可再生缓存只读盘点（零依赖，标准库；⛔ 不删任何文件）。

为什么有这个脚本：skill 目录会随使用长出可再生缓存（__pycache__／node_modules／
.venv／.pytest_cache／字体比对中间产物），体积大头与项目资产混在一起，肉眼分不清
「删了能重建」与「删了就没了」。本脚本把两者分开：每个缓存条目给
种类／路径／体积／可再生证据／回收风险五样，⛔ 证明不了可再生的只标体积、不建议回收。

真值纪律：所有数字从盘上现算（st_size 累加），⛔ 不另存计数文件当真值源。
回收纪律：只打印建议命令，⛔ 不执行；回收动作由人确认后另行执行。

三层降级：
  ① 核心（识别＋只读报告）零依赖，拷过去就能跑；
  ② 增强：git 可用且目录在仓库里时，ignore 覆盖判定走 `git check-ignore`（逐条真判）；
  ③ git 不在就静默退回 .gitignore 文本匹配，诊断里记一行「增强未启用：缺 git」。
  两条路径输出同一套字段，⛔ 降级版不伪造增强版才有的判定。

用法：
  python3 scripts/cache-report.py                 # 盘点本 skill（脚本所在目录的上一级）
  python3 scripts/cache-report.py <目录> [...]    # 盘点指定目录
  python3 scripts/cache-report.py --repo <skills根>  # 全库 pycache 视图，按 skill 体积排序
  加 --json：末行输出一行机器可读摘要。

退出码：0 报告正常产出；2 输入错（目录不存在）。⛔ 没有「删缓存」退出码——本脚本不删。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# 缓存目录种：命中即整目录作为一个条目，不再往里拆。
CACHE_DIRS = {'__pycache__', 'node_modules', '.venv', '.pytest_cache', '.inksong-cmp'}
# 走树时永远不进的门（与缓存判定无关，纯防误扫）。
NEVER_ENTER = {'.git'}


def dir_bytes(path: Path) -> tuple[int, int, float]:
    """(字节数, 文件数, 最新 mtime)。现算，不缓存。"""
    total = count = 0
    newest = 0.0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in NEVER_ENTER]
        for f in files:
            try:
                st = os.stat(os.path.join(root, f))
            except OSError:
                continue
            total += st.st_size
            count += 1
            newest = max(newest, st.st_mtime)
    return total, count, newest


def human(n: int) -> str:
    for unit in ('B', 'K', 'M', 'G'):
        if n < 1024 or unit == 'G':
            return f"{n:.1f}{unit}" if unit != 'B' else f"{n}B"
        n /= 1024
    return f"{n:.1f}G"


def find_caches(root: Path) -> list[dict]:
    """走一遍树，收缓存目录条目＋散落的 .pyc（__pycache__ 之外的）。"""
    entries: list[dict] = []
    stray: dict[Path, list[Path]] = {}
    for cur, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in NEVER_ENTER]
        hit = [d for d in dirs if d in CACHE_DIRS]
        for d in hit:
            p = Path(cur) / d
            b, c, mt = dir_bytes(p)
            entries.append({'kind': d, 'path': p, 'bytes': b, 'files': c, 'mtime': mt})
        dirs[:] = [d for d in dirs if d not in CACHE_DIRS]  # 缓存目录整体计，不重复拆
        for f in files:
            if f.endswith('.pyc'):
                stray.setdefault(Path(cur), []).append(Path(cur) / f)
    for parent, ps in sorted(stray.items()):
        b = sum(p.stat().st_size for p in ps if p.exists())
        mt = max((p.stat().st_mtime for p in ps if p.exists()), default=0.0)
        entries.append({'kind': '散落 .pyc', 'path': parent, 'bytes': b,
                        'files': len(ps), 'mtime': mt, 'stray': ps})
    return entries


def rebuild_evidence(e: dict, root: Path) -> tuple[str, str, str]:
    """返回 (可再生证据, 建议重建/回收口, 风险)。证明不了 → 证据为空，只标体积。"""
    kind, p = e['kind'], e['path']
    if kind == 'node_modules':
        pkg = root / 'package.json'
        lock = next((root / n for n in ('package-lock.json', 'pnpm-lock.yaml', 'yarn.lock')
                     if (root / n).exists()), None)
        if pkg.exists():
            cmd = 'npm ci' if lock and lock.name == 'package-lock.json' else 'npm install'
            ev = pkg.name + ('＋' + lock.name if lock else '（无 lock，版本可能漂移）')
            return ev, f'rm -rf "{p}" && cd "{root}" && {cmd}', '删后自带闸需先重装依赖才能跑'
        return '', '', '⛔ 无 package.json，证明不了可再生——不收'
    if kind == '.venv':
        for cand in ('requirements.txt', 'pyproject.toml'):
            if (root / cand).exists():
                return cand, f'python3 -m venv <库外路径> && <venv>/bin/pip install -r {cand}', '删后闸依赖需重装'
        st = root / 'SELFTEST.md'
        if st.exists() and 'pip install' in st.read_text(encoding='utf-8', errors='replace'):
            return 'SELFTEST.md（内含 pip install 清单）', '按 SELFTEST.md §0 在库外重建 venv', '删后闸依赖需重装；库内 venv 本身违反 SELFTEST 规矩'
        return '', '', '⛔ 无依赖清单，证明不了可再生——不收'
    if kind == '__pycache__':
        srcs = list(p.parent.glob('*.py'))
        if srcs:
            return f'源 .py 在（{len(srcs)} 支），import 自动重建', f'rm -rf "{p}"', '无——下次运行自动重长'
        return '', '', '⛔ 同目录无 .py 源，证明不了——不收'
    if kind == '散落 .pyc':
        ok = [q for q in e.get('stray', []) if q.with_suffix('.py').exists()]
        if ok and len(ok) == e['files']:
            return '逐枚有同名 .py 源', f'删除 {p} 下 listed .pyc（人确认后）', '无——import 自动重建'
        return '', '', '⛔ 部分/全部无同名源（可能是多版本残留），证明不了——不收，只标体积'
    if kind == '.pytest_cache':
        if (root / 'tests').is_dir() or (root / 'pytest.ini').exists() or (root / 'pyproject.toml').exists():
            return 'pytest 重跑自建', f'rm -rf "{p}"', '无'
        return '', '', '⛔ 未见测试目录/配置——不收'
    if kind == '.inksong-cmp':
        gen = []
        for sp in list((root / 'scripts').glob('*.py')) + list((root / 'scripts').glob('*.sh')):
            if sp.stem.replace('_', '-') == 'cache-report':  # ⛔ 盘点器自带该目录名，不算生成脚本
                continue
            try:
                if '.inksong-cmp' in sp.read_text(encoding='utf-8', errors='replace'):
                    gen.append(sp.name)
            except OSError:
                pass
        if gen:
            return '生成脚本：' + '、'.join(gen), f'重跑 {gen[0]} 重建；回收 rm -rf "{p}"', '中间产物，重跑可再生'
        return '', '', '⛔ 无生成脚本提及本目录，证明不了可再生——暂不回收，只标体积'
    return '', '', ''


def ignore_covered(paths: list[Path], root: Path) -> tuple[dict, str]:
    """ignore 覆盖判定。增强：git check-ignore；降级：.gitignore 文本匹配。同一套字段。"""
    diag = ''
    git = shutil.which('git')
    in_repo = False
    if git:
        r = subprocess.run([git, 'rev-parse', '--is-inside-work-tree'], cwd=root,
                           capture_output=True, text=True)
        in_repo = r.returncode == 0 and r.stdout.strip() == 'true'
    if git and in_repo:
        cov = {}
        for p in paths:
            r = subprocess.run([git, 'check-ignore', '-q', str(p)], cwd=root, capture_output=True)
            cov[p] = r.returncode == 0
        return cov, diag
    diag = '增强未启用：缺 git（或不在仓库里），ignore 覆盖退回 .gitignore 文本匹配'
    pats: list[str] = []
    for gi in (root / '.gitignore', root.parent.parent / '.gitignore'):
        if gi.exists():
            pats += [ln.strip() for ln in gi.read_text(encoding='utf-8', errors='replace').splitlines()
                     if ln.strip() and not ln.startswith('#')]
    cov = {}
    for p in paths:
        rel = str(p)
        cov[p] = any(pat.rstrip('/') and (pat.rstrip('/') in rel or pat in rel) for pat in pats)
    return cov, diag


def report(root: Path, as_json: bool) -> int:
    entries = find_caches(root)
    cov, diag = ignore_covered([e['path'] for e in entries], root)
    now = time.time()
    total = sum(e['bytes'] for e in entries)
    unproven = 0
    print(f"缓存只读盘点：{root}")
    print(f"{'种类':<14}{'体积':>9}{'文件':>7}{'龄(天)':>8}  ignore  路径（相对根）／证据或风险")
    for e in sorted(entries, key=lambda x: -x['bytes']):
        ev, cmd, risk = rebuild_evidence(e, root)
        if not ev:
            unproven += 1
        age = int((now - e['mtime']) / 86400) if e['mtime'] else -1
        rel = e['path'].relative_to(root)
        mark = '兜住' if cov.get(e['path']) else '⛔漏'
        print(f"{e['kind']:<14}{human(e['bytes']):>9}{e['files']:>7}{age:>8}  {mark}  {rel}")
        print(f"    {ev or risk}")
        if cmd:
            print(f"    回收口（仅建议，人确认后执行）：{cmd}")
    print(f"合计 {len(entries)} 处 / {human(total)}；未证明可再生 {unproven} 处（只标体积，不建议回收）")
    if diag:
        print(diag)
    print("⛔ 本脚本只读：不删文件、不写计数、不自动提交。资产目录（assets/examples/references 等）不在回收范围。")
    if as_json:
        print(json.dumps({'ok': True, 'root': str(root), 'entries': len(entries),
                          'bytes': total, 'unproven': unproven}, ensure_ascii=False))
    return 0


def repo_view(skills_root: Path, as_json: bool) -> int:
    """全库 pycache 视图：按 skill 统计 .pyc 与 __pycache__，体积排序。只报不删。"""
    rows = []
    for sk in sorted(p for p in skills_root.iterdir() if p.is_dir()):
        nb = nc = nd = 0
        tags: dict[str, int] = {}
        for cur, dirs, files in os.walk(sk):
            dirs[:] = [d for d in dirs if d not in NEVER_ENTER]
            if os.path.basename(cur) == '__pycache__':
                nd += 1
            for f in files:
                if f.endswith('.pyc'):
                    fp = os.path.join(cur, f)
                    try:
                        nb += os.stat(fp).st_size
                    except OSError:
                        continue
                    nc += 1
                    m = re.search(r'cpython-\d+', f)
                    tag = m.group(0) if m else '无tag'
                    tags[tag] = tags.get(tag, 0) + 1
        if nc or nd:
            rows.append((sk.name, nb, nc, nd, tags))
    rows.sort(key=lambda r: -r[1])
    print(f"全库 pycache 视图（{skills_root}，现算，只报不删）")
    tb = tc = td = 0
    for name, nb, nc, nd, tags in rows:
        tb += nb
        tc += nc
        td += nd
        tagstr = ' '.join(f"{k}×{v}" for k, v in sorted(tags.items()))
        print(f"{human(nb):>9}  {nc:>5} pyc  {nd:>4} 目录  {name}  [{tagstr}]")
    print(f"合计 {tc} 枚 .pyc / {td} 个 __pycache__ / {human(tb)}")
    if as_json:
        print(json.dumps({'ok': True, 'pyc': tc, 'pycache_dirs': td, 'bytes': tb}, ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description='可再生缓存只读盘点（⛔ 不删文件）')
    ap.add_argument('roots', nargs='*', help='要盘点的目录；缺省＝本 skill 根')
    ap.add_argument('--repo', metavar='SKILLS_ROOT', help='全库 pycache 视图')
    ap.add_argument('--json', action='store_true', help='末行机器可读摘要')
    a = ap.parse_args()
    if a.repo:
        p = Path(a.repo).resolve()
        if not p.is_dir():
            print(f'输入错：{p} 不是目录', file=sys.stderr)
            return 2
        return repo_view(p, a.json)
    roots = [Path(r).resolve() for r in a.roots] or [Path(__file__).resolve().parent.parent]
    rc = 0
    for r in roots:
        if not r.is_dir():
            print(f'输入错：{r} 不是目录', file=sys.stderr)
            return 2
        rc = max(rc, report(r, a.json))
    return rc


if __name__ == '__main__':
    sys.exit(main())