# 版式结构语料（50 版式，只取结构）

**来源**：`bvb6417/ppt-studio`（MIT）。⛔ 只取**不受版权保护的抽象结构**——槽位数量与类型、
图文槽位比、层级深度（用到的组件种类数）、结论带与否、页码与来源脚注与否。**没有**取它的配色、字体、
装饰、页眉页脚家族、文案、代码实现；一件文件都没有复制。见 `ATTRIBUTION.md`。

**怎么来的**：`scripts/layout-corpus-extract.py --src <ppt-studio 仓库> --out /tmp/facts-50.json`
机械抽取（AST 读函数签名与调用面，旋钮参数剔除），入库后由 `references/layout-corpus/eval-50.json` 冻结；
本表由它生成：`python3 scripts/check-recipe-coverage.py --regen-md`。⛔ 别手改表，改 JSON 后重跑。

**读数**（`python3 scripts/check-recipe-coverage.py`）：命中 45/50（自证 33 ＝ 无注 30 ＋ 接法注 2 ＋ 校准注 1；人工裁定 12）、未识别 5、无解 0、误配 0、分歧 0。
无解 0 条，但 50 条里**只有 33 条是规则自证**：12 条人工裁定（规则判向与金标不符，人压过规则）、5 条未识别（规则压根没判出，靠人给了金标）。⛔ 报「50/50 全覆盖」时要把这两句带上。

列的含义：
- **槽位**：内容槽（`名:类`），类 = text/list/media/chart/table/kpi/process；旋钮参数（列宽、字号、对齐、叠压）已剔除。
- **图:文**：图表类槽位数 : 文字类槽位数（**槽位计，不是像素面积**）。
- **层**：该版式直接调用的版式组件种类数（越多＝页面分块越深）。
- **结**：是否有结论带（`✓`/`—`）。**号**：是否自带页码/编号。**注**：是否带来源脚注。
- **映射**：来雪亭 17 族 41 式落点；`— 无解` 表示本库没有等价骨架。

| # | 版式（`up:` ＝上游 ppt-studio 名，不是本库 stem） | 槽位 | 图:文 | 层 | 结 | 号 | 注 | 映射 |
|---|------|------|-------|----|----|----|----|------|
| 01 | `up:achievements` | `stats:kpi` `images:media` `headline:text` `captions:list` | 1:3 | 4 | ✓ | ✓ | ✓ | `data/data-stat` |
| 02 | `up:agenda` | `items:list` `descs:list` `image:media` | 1:2 | 0 | — | ✓ | — | `toc/toc` |
| 03 | `up:architecture` | `tiers:list` `sides:list` `statement:text` `conclusion:text` | 0:4 | 1 | ✓ | ✓ | ✓ | `diagram/arch` |
| 04 | `up:awards` | `columns:table` `rows:table` `banner:text` `certificates:list` `statement:text` `conclusion:text` | 2:4 | 1 | ✓ | ✓ | ✓ | `data/data-table` |
| 05 | `up:band` | `statement:text` `items:list` | 0:2 | 0 | — | — | ✓ | `text/text-band` |
| 06 | `up:band_cards` | `cards:list` `headline:text` `text:text` `kpis:kpi` `pills:list` `image:media` `caption:text` `conclusion:text` | 1:7 | 4 | ✓ | ✓ | ✓ | `image-set/image-band` |
| 07 | `up:bands` | `bands:list` `statement:text` `conclusion:text` | 0:3 | 1 | ✓ | ✓ | ✓ | `text/text-band` |
| 08 | `up:bullets` | `points:list` `image:media` `lead:text` `image_caption:media` | 2:2 | 0 | — | ✓ | ✓ | `text/text` |
| 09 | `up:cards` | `items:list` `summary:text` | 0:2 | 0 | ✓ | ✓ | ✓ | `text/text` |
| 10 | `up:chart_page` | `chart:chart` `points:list` `kpis:kpi` `chart_title:text` `unit:text` `summary:text` | 1:5 | 0 | ✓ | ✓ | ✓ | `charts/chart-axis` |
| 11 | `up:columns` | `statement:text` `conclusion:text` | 0:2 | 8 | ✓ | ✓ | ✓ | `data/data-panels` |
| 12 | `up:compare` | `left:text` `right:text` `rows:table` `highlight:text` `summary:text` | 1:4 | 0 | ✓ | ✓ | ✓ | `compare/compare` |
| 13 | `up:cover` | `image:media` | 1:0 | 0 | — | — | — | `cover/cover` |
| 14 | `up:cycle` | `steps:process` `center:text` `center_sub:text` `statement:text` `conclusion:text` | 0:5 | 2 | ✓ | ✓ | ✓ | `ring/ring-cycle` |
| 15 | `up:ending` | （无内容槽） | — | 0 | — | — | — | `end/end` |
| 16 | `up:figure` | `image:media` `caption:text` `points:list` `fig_no:text` | 1:3 | 0 | — | ✓ | ✓ | `image/image-single` |
| 17 | `up:figure_text` | `image:media` `caption:text` `blocks:list` `points:list` `statement:text` `header:table` `conclusion:text` | 2:5 | 6 | ✓ | ✓ | ✓ | `image/image-split` |
| 18 | `up:framework` | `center:text` `ring:text` `accents:list` `arcs:list` `left:text` `right:text` `banner:text` `palette:text` `highlight:text` `statement:text` `conclusion:text` | 0:11 | 0 | ✓ | ✓ | ✓ | `ring/ring-map` |
| 19 | `up:history` | `events:process` `banner:text` `statement:text` `conclusion:text` | 0:4 | 1 | ✓ | ✓ | ✓ | `process/process-timeline` |
| 20 | `up:hub` | `center:text` `items:list` `center_sub:text` | 0:3 | 0 | — | ✓ | ✓ | `ring/ring-hub` |
| 21 | `up:image_grid` | `images:media` | 1:0 | 0 | — | — | ✓ | `image-set/image-set` |
| 22 | `up:innovations` | `items:list` `image:media` `caption:text` | 1:2 | 5 | — | ✓ | ✓ | `text/text` |
| 23 | `up:kpis` | `items:list` `lead:text` `summary:text` | 0:3 | 0 | ✓ | ✓ | ✓ | `data/data-stat` |
| 24 | `up:lab_team` | `stats:kpi` `headline:text` `leader:text` `members:list` `columns:table` `rows:table` `left_header:text` `right_header:text` `statement:text` `conclusion:text` | 2:8 | 3 | ✓ | ✓ | ✓ | `image-set/image-set` |
| 25 | `up:layers` | `levels:list` `statement:text` `conclusion:text` | 0:3 | 5 | ✓ | ✓ | ✓ | `diagram/arch` |
| 26 | `up:leader` | `name:text` `photo:media` `honors:list` `points:list` `awards:list` `groups:list` `statement:text` `conclusion:text` | 1:7 | 2 | ✓ | ✓ | ✓ | `image-set/image-card` |
| 27 | `up:matrix` | `items:list` `highlight:text` | 0:2 | 0 | — | ✓ | ✓ | `data/data-panels` |
| 28 | `up:milestones` | `events:process` `statement:text` `highlight:text` `conclusion:text` `stats:kpi` | 0:5 | 4 | ✓ | ✓ | ✓ | `process/process-timeline` |
| 29 | `up:need_cards` | `cards:list` `statement:text` `converge:text` `conclusion:text` | 0:4 | 1 | ✓ | ✓ | ✓ | `text/text-band` |
| 30 | `up:outcomes` | `items:list` `center:text` `figures:media` `statement:text` `conclusion:text` | 1:4 | 2 | ✓ | ✓ | ✓ | `data/data-stat` |
| 31 | `up:panels` | `panels:list` `statement:text` `conclusion:text` `weights:list` | 0:4 | 3 | ✓ | ✓ | ✓ | `data/data-panels` |
| 32 | `up:problems` | `items:list` `lead:text` `conclusion:text` | 0:3 | 7 | ✓ | ✓ | ✓ | `text/text-band` |
| 33 | `up:process` | `steps:process` `summary:text` | 0:2 | 0 | ✓ | ✓ | ✓ | `process/process-steps` |
| 34 | `up:process_matrix` | `steps:process` `cells:list` `rows:table` `phases:list` `statement:text` `conclusion:text` | 1:5 | 2 | ✓ | ✓ | ✓ | `process/process-roadmap` |
| 35 | `up:profile` | `name:text` `groups:list` `role:text` `photo:media` `direction:text` `conclusion:text` | 1:5 | 2 | ✓ | ✓ | ✓ | `image-set/image-card` |
| 36 | `up:pyramid` | `levels:list` | 0:1 | 0 | — | ✓ | ✓ | `diagram/arch` |
| 37 | `up:quote` | `text:text` | 0:1 | 0 | — | — | ✓ | `quote/quote` |
| 38 | `up:references` | `refs:list` | 0:1 | 0 | — | ✓ | ✓ | `text/text` |
| 39 | `up:risks` | `risks:list` `statement:text` `conclusion:text` | 0:3 | 0 | ✓ | ✓ | ✓ | `text/text-band` |
| 40 | `up:route` | `target:text` `questions:list` `topics:list` `left_image:media` `right_image:media` `labels:list` `left_caption:text` `right_caption:text` | 2:6 | 4 | — | ✓ | ✓ | `diagram/flow` |
| 41 | `up:schedule` | `periods:list` `tasks:list` `statement:text` | 0:3 | 1 | — | ✓ | ✓ | `process/process-gantt` |
| 42 | `up:section` | `desc:text` `label:text` | 0:2 | 0 | — | ✓ | — | `section/section` |
| 43 | `up:split` | `panels:list` | 0:1 | 0 | — | ✓ | ✓ | `split/split` |
| 44 | `up:table_page` | `columns:table` `rows:table` `note:text` `summary:text` | 2:2 | 0 | ✓ | — | ✓ | `data/data-table` |
| 45 | `up:team` | `members:list` | 0:1 | 0 | — | — | ✓ | `image-set/image-set` |
| 46 | `up:text_image` | `heading:text` `text:text` `image:media` `points:list` `caption:text` | 1:4 | 0 | — | — | ✓ | `image/image-split` |
| 47 | `up:timeline` | `events:process` `highlight:text` | 0:2 | 0 | — | ✓ | ✓ | `process/process-timeline` |
| 48 | `up:topics` | `topics:list` `banner:text` `statement:text` `conclusion:text` | 0:4 | 1 | ✓ | ✓ | ✓ | `text/text-band` |
| 49 | `up:tree` | `root:text` `children:text` `root_sub:text` `statement:text` `conclusion:text` | 0:5 | 0 | ✓ | ✓ | ✓ | `diagram/arch` |
| 50 | `up:versus` | `ours:list` `others:list` `statement:text` `conclusion:text` | 0:4 | 2 | ✓ | ✓ | ✓ | `compare/compare` |
## 无解清单（0）：这些骨架本库还没有

（无。50 条版式都有结论——这一节留着，下一个缺口一出现就看得见。）

## 人工裁定清单（12）：规则判向与金标不符，人压过规则

**判据是「规则判向 ≠ 金标」，与写没写注释无关**：写过注释但规则同向的 3 条（`columns`／`panels`／`references`）**不在此清单**，它们是自证里的带注档（见下节）。⛔ 也别反读成「凡写注释就豁免」——注释不改变计法，只改变复核优先级。

新增裁定必须带 `recheck`（一句复核条件）；缺了只告警，但在这里看得见。

- `up:band_cards`（L06）：金标 `image-set/image-band` vs 规则 `data/data-stat`（改前规则判 `data/data-stat`） — 图带压卡：图带 440 + 结论行压带内 + 白卡骑压；本库 image-set 有 .ride，但金标取 image-band 更贴｜若 image-set 分出「图带骑压」细式（rule 能认 440 高图带＋压带结论行）即改回自证
- `up:bullets`（L08）：金标 `text/text` vs 规则 `image-set/image-set`（改前规则判 `image-set/image-set`） — 要点为主、侧图为辅；规则看到侧图就判图族，金标仍按要点归 text｜若 rule 加入「侧图为辅 ⇒ 不计入图族」的主次判据后重看
- `up:cover`（L13）：金标 `cover/cover` vs 规则 `image/image-single`（改前规则判 `image/image-single`） — 封面是结构页，不走图族；规则只看到单图｜若 rule 认出封面结构（单图＋大标题＋无正文）即为自证，删本条
- `up:figure_text`（L17）：金标 `image/image-split` vs 规则 `image/image-single`（改前规则判 `image/image-single`） — 图占主位、说明分块；规则因无 heading 判单图，金标按图+文并列算 image-split｜若 rule 支持「无 heading 但有 caption/说明块 ⇒ image-split」后重看
- `up:innovations`（L22）：金标 `text/text` vs 规则 `image/image-single`（改前规则判 `image/image-single`） — 创新点＝要点列表 + 配图；规则按配图判单图，金标按内容主体归 text｜同 bullets：图上/文主的判据一旦落地，本条重判
- `up:kpis`（L23）：金标 `data/data-stat` vs 规则 `text/text`（改前规则判 `text/text`） — KPI 三数卡；槽位叫 items 但内容是数值卡，金标归 data-stat｜若 rule 按槽位内容类型（数值卡 KPI 型）而非槽名判，本条重判
- `up:lab_team`（L24）：金标 `image-set/image-set` vs 规则 `data/data-table`（改前规则判 `data/data-table`） — 团队页＝成员表 + 数卡，本库 image-set 的 team 段接它；规则按 rows 判数据表｜若 rule 认出 members:table 是成员表而非数据表，改回自证
- `up:leader`（L26）：金标 `image-set/image-card` vs 规则 `image/image-split`（改前规则判 `image/image-split`） — 负责人页＝人像 + 履历要点，金标归 image-card（左文右图卡）｜若 image-card 的槽位签名（人像＋履历要点）能被 rule 判出，改回自证
- `up:outcomes`（L30）：金标 `data/data-stat` vs 规则 `ring/ring-hub`（改前规则判 `ring/ring-hub`） — 成果页＝中心图 + 外围条目，金标按数卡归 data-stat；规则判 ring-hub｜若 rule 区分「中心图＋外围条目」(ring-hub) 与数卡，本条重判
- `up:profile`（L35）：金标 `image-set/image-card` vs 规则 `image/image-split`（改前规则判 `image/image-split`） — 个人简介＝人像 + 分组信息，金标归 image-card｜同 leader：image-card 签名可判后重看
- `up:route`（L40）：金标 `diagram/flow` vs 规则 `image-set/image-set`（改前规则判 `image-set/image-set`） — 技术路线＝双图 + 问答节点，金标归 diagram/flow（有向流程）｜若 rule 支持「双图＋问答节点 ⇒ diagram/flow」后重判
- `up:team`（L45）：金标 `image-set/image-set` vs 规则 `text/text`（改前规则判 `text/text`） — 团队页只有 members 一组人像条目，无正文；本库 image-set 的 team 段接它｜若 rule 认出 members:list 全人像条目 ⇒ image-set/team，改回自证

## 未识别清单（5）：规则压根没判出，靠人给了金标

- `up:architecture`
- `up:layers`
- `up:schedule`
- `up:section`
- `up:split`

⛔ 这一栏**不计命中**（旧版把它并进自证，等于把「没判」记成「判对」）。

## 自证带注（3）：规则同向，但人留过注

计命中、⛔ 不并进裁定；「校准注」表示这条的规则同向是判据改动后的结果，复核优先级高于无注自证。

- `up:columns`（L11）· 接法注：statement 下并列 N 栏（每栏小标题＋浅卡）；只抽到 statement/conclusion 两槽，判据落在版式名与「每栏自带标题」的骨架事实上
- `up:panels`（L31）· 接法注：ribbon 头面板组＋主句＋结论带；本库 2026-11-26 补 data-panels 接它（栏内 1–2 条、顶边分栏）
- `up:references`（L38）· 校准注：编号文献清单＝纯列表文本（单槽 refs/list），本库 text 族的要点式接得住；写作用 ref 参数落编号与悬挂缩进、>8 条分两栏

## 怎么用这份语料

1. **选式回归**：改 `check-recipe-coverage.py` 的 `rule()` 或加新式后，重跑该闸；`误配` 必须 0，
   `无解` 数下降才说明补对了式。
2. **补式顺序**：当前无解 0，暂无该补的式；新缺口出现后先看它被几条无解项指向，再决定补式还是补判据。
3. **别抄视觉**：语料里没有任何颜色/字号/装饰。要看它的 gallery 图可以，但那是**看**，不是复制。
