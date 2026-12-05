# 改件（restyle）：给现成 deck 做审美升级，⛔ 不碰内容

**一句话**：先诊断、再出 plan、后落产物；只四类手术；原件只读、产物另存；改完过内容对账与版面闸。

## 什么时候用

- 手上有**已经能读**的 deck（原生 `.pptx` 或 B 出口 `.html`），只是版面病：越栅格、层级多、图文比失衡、近空页。
- ⛔ 不做：从零生成（走 workflow Step 3–7）、换主题／换风格键（走 `references/modification-guide.md`）、改文案。

## 两个脚本

| 脚本 | 管什么 | 典型调用 |
|---|---|---|
| `scripts/check-layout-health.py` | 只读诊断：L1（复用 `check-density.py`，未到场时内置同口径）＋ L2 栅格／对齐 ＋ L3 层级／节奏 | `python3 scripts/check-layout-health.py deck.html --json` |
| `scripts/restyle-deck.py` | plan／apply／parity／verify／review／rollback | `plan --input deck.pptx --intensity medium --out plan.json` |

诊断表七列固定：页号、跨列数、间距方差、重心偏移、层级数、字号比、重复率（另附越栅格与判定）。
阈值在 `check-layout-health.py` 的 `TH`，首版经验值；要改必须在本卡 evidence 里写理由，⛔ 不许为了让产物变绿而调阈值。

## 四类手术（schema 层只认这四个值）

- `delete` 删冗余元素：同页重复标签、空盒、装饰线。HTML 用 `display:none`，⛔ 不抽文本。
- `align` 吸附 8% 栅格／统一基线。
- `hierarchy` 只改字号档与色阶，⛔ 不动字形与字体族。
- `ratio` 图文占比、页边距、栏宽。

其它任何值（改文案、换主题色、替换图片）一律拒收，并报出 `ops[第几条]`——这就是「改件」与「重做」的分界。

## 三档强度

- **light**：只 delete／align；⛔ 不并页、⛔ 不改页序。改动量必须最小。
- **medium**：加 hierarchy／ratio；允许并页，但每条并页必须写 `reason`。
- **heavy**：允许重排；`readback.required` 必须为 true，落产物后必须跑一次 `verify` 回读。

## 标准流程

```bash
S=scripts/restyle-deck.py
python3 scripts/check-layout-health.py deck.html --out before.json      # 1 诊断
python3 $S plan --input deck.html --intensity medium --out plan.json    # 2 出 plan
python3 $S apply --plan plan.json --out deck-restyled.html              # 3 落产物（原件只读）
python3 $S verify --plan plan.json --product deck-restyled.html --fit   # 4 回读＋对账＋闸
python3 $S rollback --plan plan.json --purge                            # 5 不满意：删产物，原件仍在
```

- **零漂移**：`parity` 逐项比对数字、单位、专名（引号内与拉丁词）、备注、页标题；任一漂移 exit 1。
- **可回滚**：plan 记原件 `sha256`；`rollback` 先核原件未动，再删产物。原件从不被打开写入。
- **中断**：`apply --interrupt-after N` 模拟执行到一半退出——原件哈希不变、不落产物、可重跑。

## 回读（视觉检视只收结构化 diff）

`review --diff diff.json` 只收：页号、问题类型（overflow／overlap／misalign／hierarchy／density／ratio／color-contrast）、现状值、期望值、判据编号；最多一轮、最多 3 页。
⛔ 拒收自然语言指令（「再往左一点」「整体更高级些」）——那会把改件拉回无上限返修。
无多模态通道时用 `review --degraded`，result.md 必须明写「视觉检视未做」，只认只读闸。

## 入口分级（当前）

- ✅ 原生 `.pptx`、`.html`／`.htm` deck。
- ⛔ `.png`／`.jpg`／`.pdf`：需要「结构重建双入口」的抽取层（61201LM 那条线），本层会直接拒绝并点名依赖，⛔ 不拿 OCR 当版面读数。
- PPTX 的并页是形状深拷 + 删源页；HTML 的并页是把源页子元素搬进目标页并隐藏源页（文本仍在 DOM 里，故对账不漂移）。

## 已知边界（⛔ 别假装）

- 同列**等距**受版式族的 CSS gap 控制，单元素 `align` 改不了；诊断会如实报 `spacing_cv`，修它属于换版式／重排，不在四类手术里。
- `delete` 在 HTML 里是视觉隐藏、不是删节点——这是为内容对账留证；要真删节点走人工改源。
- 首版没有截图／PDF 抽取，也没有真正的多模态回读通道；两者都在 result.md 里明写。
