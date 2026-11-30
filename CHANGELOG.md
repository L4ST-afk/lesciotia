# 来雪亭 · 变更记录

`中文 · [English](CHANGELOG.en.md)`

本文件从 2026-11-24 起建立，此前 5 次提交按提交信息回填。

## 未发版（2026-12-01，第十一件瓦作「音像城」）

- **新增 `assets/themes/yinxiang-cheng.css`（音像城 Audio & Video Ctr，荧屏厅）**：把天明渡 Aurora 网页 GUI 的「荧屏 on」态拆成可排版瓦作——磷光字、1px/3px 扫描线（α≤.05）、下缘水光焦散、1px 棱镜边；⛔ 不画显像管/喇叭/遥控器，⛔ 不做彩虹面与彩虹字。
- **字体内化**：标题 `ShanWeiZhouHei 16`（扇尾胄黑 16，子集 6751 字 / 358 KB）、正文 `RenOuFangSong 16`（人偶仿宋 16，7543 字 / 605 KB），均 SIL OFL 1.1，`OFL.txt` 随包，登记进 `assets/fonts/FONTS.md` 并重跑 `measure-metrics.py`（fonts=14）。⛔ 族名只用 name 表拉丁名，中文别名不进回退链（否则 `local()` 静默失效、F4/F7 判红）。
- **配色收口**：品牌色砍到两枚（`--accent #57C8FF` L\*76.4 / `--accent-2 #A678F0` L\*59.7，ΔL\*16.7）；琥珀 `#FFB257` 与磁头红 `#FF6F91` 改挂 `--warn` / `--bad`。首版青与琥珀同 L\*（ΔL\*1.9）被判「灰阶分不开」，是这套口径的由来。
- **接入流水线**：`gen-theme-preview.py` 加 `YINXIANG_OVERRIDE` 与 `yinxiang-cheng` 分支；`check-preview-sync.py` 登记色板、导览语汇（荧屏/水光）与九个 `.yx-*` 材质归属；`export-theme-textures.py` 增 `THEME_MATERIAL_WORDS` 按主题补词（现象类材质不进全局词表），导出 10 张；预览页 `examples/previews/yinxiang-cheng-theme-preview.html`、切片 `docs/themes/yinxiang-cheng.png` 已出。
- **计数同步**：主题 10→11（`SKILL.md`、`README.md`、`ATTRIBUTION.md`、`references/path-b-html.md`、`references/styles-unified.md`、`assets/themes/README.md`、`assets/layouts/cover.html`）；`check_doc_claims.py` 540 项全过。
- **收尾两处（同一轮）**：① 焦散样片单出圆裁适配版 `.yx-caustic-disc`（76px 圆盘放不下整幅焦散，收半径到 5/6/13px 环距并抬中心亮部），正本 `.yx-caustic` 仍给整页用，`check-preview-sync.py` 的材质归属表随之改登记；② 导航当前项由实心琥珀改为「琥珀描边 + 实心圆点」（实心留给主按钮，缩到 900 宽切片上字不再被顶光带挤扁；圆点走 `::before`——本作 `::after` 是 1px 棱镜环，拿去画点会被 `inset:0` 拉成一条边）；③ 命名补副题，对外写「音像城 ｜ 荧屏厅印象（Audio & Video Ctr · Screen Hall）」，与万航渡的「纸绘动画印象」同句式。
- **主次调换（2026-12-01 用户指令）**：钨丝琥珀升为主色 `--accent #E08A34`，磷光青降为次色 `--accent-2 #57C8FF`，棱镜紫接 `--warn`。主色不取灯丝 `#FFB257`（与青同 L\*，ΔL\* 1.9 必判「分不开」），取深一档的钨丝色（L\*65.2，ΔL\* 11.2）。连带改：主按钮与比例条凝胶转钨丝、分类标签从琥珀改挂次色青、`--accent-ink` 改焦褐 `#1B1206`（压琥珀 6.9:1）、`--grad` 与 `--divider-accent` 重排；预览色板文案、MINI_SPEC、`CATEGORY / PHOSPHOR` 与 `SELECTED / TUNGSTEN` 两个 cap 同步。
- **主按钮描边（2026-12-01 用户指出）**：实心琥珀按钮套着那道彩色棱镜环（`conic-gradient` 里带青与紫），描边与底色像两套配色。修法：`--accent` 的主按钮环改成同色系窄光谱（琥珀→奶油→浅棕），预览里那颗主按钮是 `.pill` 不是 `.pill-accent`，连带把 `.spec-grid > .spec-cell:first-child .pill` 的青色描边与环一起改暖；⛔ 棱镜环今后只属于玻璃件与幽灵件。
- **踩坑**：预览 override 里的 `.board>*{position:relative}` 把模板给 `.guide-panel` 的 `absolute` 顶掉（同特异度、更靠后），面板从 86/52 掉进文档流——override 内必须把 `position` 写回来。材质样片在深底上偏黑，扫描线/暗角/深海/碳板已提亮；`.mats` 补 9 列（模板默认 8 列，第九张会掉行）。

## 未发版（2026-11-29，逐页契约与选版／改版路由）

- **新增 `scripts/check-page-contract.py` 与 `references/page-contract.md`**：同一 `pages/` 正本按 A/B/C 分别校验 NN/slug、字段可解析性、A 画面、B 梁架族/式、C 页型与逐式降级、refs 本地文件；报告带正本 SHA-256 和逐页 C 路由。只读、不生成第二份 spec，不替代成稿、渲染与几何闸。
- **选版先查后加**：`_families.json` → 族页真实段与参数 → 覆盖闸 → 沿用式/参数/新增式；素材缺失、生图失败、C 降级与装不下分别处理，不套通用错误页。
- **改版按影响面验证**：单页、增删移页、整册换瓦作、论点变化与工具故障各有最小回归范围；返工按稳定主键记账，能固化的进入结构与负例，不另建第二份版式错题正本。
- **回归**：`tests/test_page_contract.py` 14 个正反例；脚本清单 42→43，References 63→64。

## 未发版（2026-11-29，命名溯源证据补齐·英文件读数对齐）

- **`references/naming.md` 出处重写**：诗题依中华书局 2018 年刘文源校笺本目录；《四部丛刊》景明本题作《至温州》，并有「杨子江／扬子江」异文，两说并列不合一。「1964 年重建并题额」「2020 年翻修」两条降为待核，只保留有据的部分（亭名取文天祥诗意、郭沫若题写；2020 年东园改造只证明亭在「罗浮雪影」景观内）。SKILL.md、README 中英同步改口径并指向该卷。
- **英文件读数对齐**：`README.en.md` 三处梁架读数由 39 式改为 41 式，与磁盘（17 族 41 式）及中文版一致。
- **`references/borrow/` 退出公开树**：吸纳清单含评审通道、视频编号与使用场景，属内部工作档；正本保留，镜像同步清单中一并排除。`.gitignore` 补 `.DS_Store` 与 `.inksong-cmp/`（回填镜像侧 2026-11-28 的修）。
- **隐私措辞清洗（仅字面）**：SELFTEST.md、`references/geometry-exits.md`、`references/pptx-hygiene.md` 里点名的评审通道与内部项目名改为中性表述；判据口径一字未动。

## 未发版（2026-11-27，广寒大道第四色「新生绿」）

- **配色新增 `--accent-4 #2BB06A`（新生绿）**：月球本色是黑白铜版，蓝与金都还是人造光的反射（地照、面罩、棱镜边）；
  绿不属于月球，它是人带上去的植物——月面上第一件会生长、会变色的东西，所以单独一档，不并进 `--grad`、不参与色雾。
- **面积口径 ≤2%，只指认不铺面**：三处落点 `.tag-sprout`（嫩芽标记，唯一实心绿，压 `--accent-4-ink`）、
  `.divider-sprout`（1px 章节细线，两端淡出）、`.card-sprout`（把卡顶那条光谱换成一条绿线：这张卡是全页唯一的活物）；
  ⛔ 不进背景、不做雾、不铺整块、不兼作状态色（成功/警告仍是 `--good` / `--warn`）。
- **明度压到 L\* 64**：比面罩金暗 12 级、比云顶蓝暗 18 级，转灰或黑白打印仍分得开；压黑 7.3:1（可做字与 1px 线），
  绿上的字 6.1:1。先试过 `#5EDC8C`（L\* 79），与金/蓝灰阶只差 3.6 / 2.3 级，塌成一层，遂降档。
- **材质样片 `.gh-sprout`（新生绿·地芽）**：黑盘里一道 1px 绿地平线加一粒芽尖，绿只从地平线长出来，⛔ 不铺满整枚样片。
- **预览板**：色板加第五格（比例条不给它分段——绿的面积本来就≈0）、图例五列、材质圆九枚；模板一字未改，
  `check-preview-sync.py` 的 `PALETTE_SPEC` 扩到五行、图例比对改为按 spec 长度取前 N 格。
- **取样器**：`export-theme-textures.py` 词表加 `sprout`，并加 `MATERIAL_SKIP_PREFIX`（`tag-`/`chip-`/`btn-`），
  否则 `.tag-sprout` 会被误当材质出成一张样片。重出 8 项，瓦作出图闸 PASS（1 条既有提醒：`.gh-reseau` 未进词表）。

## 未发版（2026-11-27，磁盘回收：可再生缓存只读盘点＋基线闸修复）

- **新增 `scripts/cache-report.py`**：零依赖只读盘点，种类/路径/体积/可再生证据/回收风险五样从盘上现算（⛔ 不删文件、不另存计数当真值源）；ignore 覆盖判定 git 在就走 `check-ignore` 真判、缺 git 静默退文本匹配并记一行诊断；`--repo` 出全库 pycache 视图（按 skill 排序、分 cpython tag）。回收口只打印建议，人确认后才执行。
- **盘点结论**：`.venv`（约 52M）有 SELFTEST.md §0 的 pip 清单作重建出处，且 SELFTEST 明令 venv 建库外——库内这份属遗留，回收建议已列待人确认；`.inksong-cmp`（约 17M）无生成脚本提及，证明不了可再生，只标体积暂不回收。⛔ assets/examples 一件未动。
- **脚本清单补账**：`references/scripts-inventory.md` 补入 7 支此前只在正文露面的脚本（measure-metrics / metrics / page_types / layout-corpus-extract / check-recipe-coverage / delivery_tier / make-guanghan-tiles）并登记 cache-report，表头计数对齐磁盘（42 支）；SKILL.md 同步。
- **References 62→63**：补登 `references/layout-corpus.md`。
- **吸纳清单v3 悬空误报修复**：19 处「未落地计划路径」改「文件名＋（拟）」写法并加凡例（全路径＝已落地可对账）；⛔ 未改 `check_doc_claims.py` 判据本身。修后文档闸 512 项全过（发船基线 25 处红）。
- **留证**：`internal-reviews/20261127-disk-reclaim-三席调研与落地.md`（三席参照已齐：水手／船长／大副各自独立检索核证）。依据航卡 `skills-disk-reclaim-p1`；改动留工作区等人签字，⛔ 不自动提交。

## 未发版（2026-11-27，出件档位路由：没工具链就退纯文本档）

> 依据：航卡 github-mirror-skills-refit-p1 的同构调研与优雅降级优化（2026-11-27）。

- **缺口**：deck 校验分两档——`check-fit.py` 用 headless Chrome 量「字有没有掉出画布」，`export-pptx.py` 用 python-pptx 出可编辑件；而 `check-deck-sync.py` / `check_doc_claims.py` / `build-deck.py` 全是标准库。此前两档之间没有路由：没装 python-pptx 时 `selftest.py` 会卡在 morph 夹具那段，纯文本档也不会被自动接上。
- **新增 `scripts/delivery_tier.py`**：探测 Chrome（`CHROME_BIN` → 平台默认路径 → PATH）与 `python-pptx` 可导入性。都在 → 走渲染档；缺一 → 走纯文本档，报告记一行「增强未启用：缺 X」，并把 `RENDER_ONLY` 三条逐条列进 `lost`。
- **Pillow 单独报**：渲染档要求 Chrome + python-pptx，Pillow 是可选中的可选——没有它仍能出件，只是断行锁不住。并进主判据会把「能出件」误判成「出不了件」。
- **同一套真值**：两档都只输出「闸名、退出码、末行摘要」三样；⛔ 纯文本档不产出任何越界像素数或断行位置。
- **三种结局分开报**：`pass` / `findings` / `incomplete`，⛔ 不让「跑不成」冒充「有发现」。
- **丢了什么**：装得下 F1–F4（字有没有越出画布、有没有被圆角切掉）、可编辑 PPTX 与 morph 同名对象、断行锁定。
- **未动**：既有闸的语义、`examples/` 下的产物、`check_doc_claims.py` 报的 25 处正文对账（另案）。

## 未发版（2026-11-26，广寒大道：预览板并入统一版式）

- **删自建预览板**：第十件瓦作原有的「广寒专用预览生成器」与「预览板模板」两个文件撤除（已删，不留备份），`examples/previews/guanghan-ave-theme-preview.html` 改由 `scripts/gen-theme-preview.py` 生成。第十件瓦作此前单开一页（左标题/两玻璃卡/模度卡），与其他九件不是同一张板；现在统一为 01 风格板 / 02 规格卡 / 03 导览板。
- **新增 `guanghan-ave` 分支**：只换环境层与语汇——暗底、铜版、réseau 格网、月平线等高圈、金属档；标题台、色板、材质样片、规格卡、导览板的骨架与其余主题一致。⛔ 不另起 CSS 骨架、不复制模板。
- **材质片改用主题自有类**：`.gh-plate` / `.gh-grain` / `.gh-reseau` / `.gh-contour` / `.gh-glass` / `.gh-metal` / `.gh-spectrum` / `.gh-ink` 定义进主题 CSS，模板通用 `.d-*` 清零；新类已登记 `check-preview-sync.py` 的 `MATERIAL_OWNERS`。
- **闸门补全**：`PALETTE_SPEC`（`--accent / --accent-2 / --accent-3 / --metal-2`）与 `GUIDE_LEXICON`（月面基地 / 矿物；禁 植被与休憩 / Century Sq / PLAZA）入表，预览闸从 1 FAIL + 1 WARN 回到 0 FAIL 0 WARN。切片裁切框回归默认 `(380,8,1520,700)`；顺手修 `gen-theme-slices.py` 里 `CROP_BY_THEME.get(theme, …)` 的未定义变量（此前任何主题都会 `NameError`）。


- **金属只作配色，不作背景**：从 MLI 多层隔热材料（镀铝聚酰亚胺薄膜，金/银两色）取银灰反光，得 `--metal-1 #E7EAED`、`--metal-2 #AEB6BE`、`--metal-3 #5B636C` 与 `--metal-ramp`（100° 双峰金属渐变），落点限定在 1px 以下面积：`.divider`、`.deck-header/.deck-footer`、`.tag-chip` 类小标签、预览板色板第五格。⛔ 不把箔片照片铺成背景或贴片——曾把 560×720 银箔贴在封面右侧，已撤（材质是配色，不是底图）。
- 同版：réseau 由位图改内联 SVG 等距平铺（96 节距、无旋转、无中心双倍），`reseau.png` 删除；中心双倍十字层一并去掉。
## 未发版（2026-11-26，广寒大道：字体与量测格网）

- **标题字体内化**：`assets/fonts/chill/ChillInorganic-WideMedium-Subset.woff2`（寒蝉无机体 WideMedium，SIL OFL 1.1，GB2312 一级 4337 字形 / 631 KB）。主题 `--font-display` 首选该字，`--font-sans` 回到宋骨黑体——**标题宽体、正文宋黑**。`@font-face` 声明 `font-weight:400 700`，避免给 Medium 单字面做合成假粗；`local()` 先命中系统族名，没装才下子集。授权见 `assets/fonts/chill/LICENSE.txt`。
- **新增量测格网 `reseau.png`**：按 réseau plate 记法做整幅 1600×900（⛔ 不平铺），5×5 十字、节距 96、整幅 5.5° 微旋、中心一枚双倍十字；白色单线、无亮核无渐隐芒、峰值 alpha 0.25，边缘略强中心让字。与已删的「十字星」区分：规则等距读作仪器格网，不是雪片。接入 `.deck::before` 第三层（`--gh-reseau`，`cover / no-repeat / center`）。

## 未发版（2026-11-26，第十件瓦作「广寒大道」）

- **新增主题 `assets/themes/guanghan-ave.css`（广寒大道 / Guanghan Ave）**：从 `guanglan-rd` fork 的暗色 Frutiger Aero 姊妹。月球没有空气，所以没有折射、没有暧昧渐变，明暗之间只有一刀硬边；颜色只出现在 1px 边上。库口径 themes 9→10，同步预览页、纹理板、风格切片、`cover.html` 与四份 references。
- **⛔ 不用任何具象月面照片**：首版封面圆盘被否，删 `moon-etch.jpg` 与 `mat-gh-moon.png`，地形改为纯 CSS 等高圈＋104° 排线，`mask-image` 向边缘淡出。
- **两张程序化底纹**（`scripts/make-guanghan-tiles.py`，固定种子、只用 numpy）：`plate.png` 1600×900 一张，四角各长一片交叉排线（104° 与 14° 两把刀互压），中腹留黑；`stars.png` 十字星 26 颗（四向细芒＋亮核，⛔ 必须按 3×3 环绕坐标各画一次，否则贴边星被裁出直缝）。`.deck::before` 三层：星 1200 / 排线 cover / 细点 480。
- **⛔ 背景不铺彩色雾**：首版 `prism.png` 大团光谱在暗底上发脏（绿紫像淤青），按用户否决删除；棱镜只留在 1px 边上。
- **色板按舱外照片重取**：地球蓝 `#4A8AE8`（压 `#05060A` 5.1:1）、面罩金 `#E8B15C`、云顶蓝 `#A9CFF5`；比例条整条改地球蓝五段，全库硬编码冰蓝换净。
- **棱镜分工**：背景的柔光交给位图（CSS 大面积柔焦会露重复），元素边缘交给 CSS（1px conic 才够锐）。卡片与三列卡顶边各压 1px 全光谱，按钮加一层极薄外晕。
- **闸门**：`check-theme-textures` 10 主题 0 提醒、`check-preview-sync` 0 FAIL/1 WARN、`check-theme-colors` with_fail 0、`check_doc_claims` 488 项全过。

## 未发版（2026-11-25，可改件结构体检）

- **新增 `references/pptx-hygiene.md`**：C 出口原生 pptx 的 8 条结构残留体检（H1 形状装饰 / H2 文字装饰 / H3 越界与零尺寸 / H4 空文本框 / H5 字号碎片 / H6 字体白名单 / H7 段落残留 / H8 粗斜体），反例优先，每条含「误读会怎么错 / 查法 / 不过怎么办」。取材自 OKPlus 15 反编译里形文规整的做法，判据与措辞按本库重写，未照抄其窗体逻辑。
- **新增 `scripts/check-pptx-hygiene.py`**：只读体检，三态退出（0 无 FAIL / 1 有 FAIL / 2 缺依赖、读不开、整页贴图件判不适用）；`--fix -o` 只删 `effectLst` 与清零段前后/缩进，几何、字号、字体不动；`--strict` 把 WARN 算红。实测 `examples/pptx/wash-sample.pptx`（4 页 960×540pt）：原样 FAIL 0 · WARN 10，`--fix` 删 `effectLst` 4 处，`--strict` 退 1，缺文件退 2。
- **接闸门**：脚本清单 30→31 支、references 60→61 份，`qa-checklist.md` C 段加体检命令，`SKILL.md` 两处计数同步。

## 未发版（2026-11-24，仓库骨架对齐）

- **补 `AGENTS.md`**：提交身份、分支与工作树、对外文件边界、中英两版同改、推前体检五条，与同系列其他仓同一套骨架。
- **补本文件**：此前本仓是唯一没有变更台账的成熟仓，改动只留在提交信息里，回看要翻 `git log`。
- **中英文件命名对齐**：`README.md` 为中文正本，`README.en.md` 为英文版，首行切换行统一为 `中文 · [English](README.en.md)`。

## 1.2.64 — 2026-11-24

同步正本 1.2.64：

- C 出口图片按 `--radius` 裁圆角。
- 九瓦作风格切片与灵感补入。
- 出口改名：网页件 / 可改件 / 影像件。
- 地名口径统一，封面入库。

## 未发版（2026-11-24，英文版对齐）

- 英文版对齐中文改写：去掉三处 `rather than` 句式与标题对仗。
- 中英 README 补封面占位注释，封面说明同步。

## 未发版（2026-11-24，README 首屏重写）

- README 首屏改为对外读者视角：先讲一份讲稿两种成稿、装什么；典故、读音、未核声明收进首屏一段。
- 清掉机器位置与「不是 A 而是 B」对仗。

## 未发版（2026-11-24，对外文案洗中性）

- 兄弟私有 skill 名 44 处、频道与职业场合词 19 处全部改写。
- 补 MIT LICENSE 与仓库对应说明。

## 0.1.0 — 2026-11-24

独立仓首次落盘：17 族梁架 / 9 瓦作 / 5 整册，A/B/C 三出口离线可跑。
