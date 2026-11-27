# 来雪亭吸纳 ppt-studio：执行清单 v3

> 标的：`github.com/bvb6417/ppt-studio`（MIT，单出口原生 pptx，50 内容版式 / 27 主题×15 皮肤 / 1850 Lucide 图标 / TeX 真字号公式 / paper→slides / COM 验版）
> 本库：来雪亭 Lesciotia v1.2.78 —— 一份 plan 三出口（A 影像 / B 单文件 HTML / C 原生 pptx 12 页型），梁架 17 族 39 式、瓦作 10、15 支 `check_*.py`
> 前提（已由作者三次修订定型）：**在线是默认环境，离线是理想态**。允许在线依赖，但每条必须写「断网降级」，不许静默失败；客户材料外发必须显式开关。
> 评审：perch auto（Qwen3.6-35B-A3B，wandb）+ DeepSeek（qoder 桥，跨公司替补）。MiniMax-M3 三次未出稿（中继 `/health` 正常、token 余量 700+ min，上游 502/超时），本清单**缺第三席**，M3 位留空。
> 落点写法（2026-11-27）：写全路径＝已落地、可对磁盘对账；只写文件名＋「（拟）」＝未落地计划，⛔ 不是本库现有文件的断言（`check_doc_claims.py` 的悬空判据只认全路径）。

---

## 一、先说结论

1. **数量不可比**。「50 版式 vs 39 式」不是缺口，真缺口是：C 侧只有 12 个页型，而 39 式里大部分没有降级声明——B 写得出来、C 导不出来，且不说。
2. **它最能给我们的不是版式，是三样工程件**：结构化的版式语料（可当回归金样本）、原生 OMML 公式入口（经 officecli 实测可行）、contact sheet + issues 这类「看得见产物」的验版手段。
3. **它不能给我们的**：单一出口、Windows+PowerPoint 绑定、auto-fit 缩字号兜底、每 deck 一段 build.py、主题只换色、1 commit 无测试。这些是它的形态，不是它的长处。

---

## 二、逐项对比（只列有判断价值的）

| 维度 | ppt-studio | 来雪亭 | 判 |
|---|---|---|---|
| 出口 | 仅 pptx | A/B/C 三出口同源 | 本库胜。它的「验版」只能验自己那一份 |
| 版式体系 | 50 个内容版式，平铺无降级 | 17 族 39 式（变体是参数）+ 12 页型导出 | 各有偏。它铺得宽，本库有层级但 C 侧收口窄 |
| 公式 | LaTeX→TeX 引擎，真字号 | **零支持**（全库无 latex/equation 代码） | **它胜，且是硬缺口** |
| 断行 | auto-fit 缩字号兜底 | 生成前用真字宽锁行，不缩字号 | 本库胜。缩字号是静默降级的坏范例 |
| 验版 | COM 驱动 PowerPoint + contact_sheet | Chrome 量 F1–F4 + G1c/G9/G10 几何对账 | 本库偏结构，缺「整册一眼看」与视觉回归 |
| 素材 | 1850 图标随包引用 | 材质位图登记、字体只随包 1 款 | 本库的许可纪律更严；它的图标 ISC 可借但要登记 |
| 论文→deck | paper-to-slides（zoom_inset、色板抽取） | 无 | 它胜，在线 LLM 时代更好做 |
| 主题 | 27×15，本质换色+装饰 | 10 套 CSS 主题，含材质与 wash 布尔 | 本库胜。「换色」不构成可吸纳项 |
| 依赖 | Windows + PowerPoint + COM | macOS/Linux + Chrome + Python | 本库胜。COM 只能当可选旁证 |

---

## 三、执行清单（11 条）

格式：**做什么 / 为什么 / 落点 / 验收 / 在线依赖与断网降级**。P0 三条先做。

### P0-1 固化断行真值源 `metrics.json`

- **做什么**：把 B 侧现在用的字宽表（Inter / 思源 / 喜脉体的 `adv_cjk`、`PX_PER_IN`、字距对）落成 `assets/metrics.json`，B 渲染、C 排版、CI 三处共读同一份，禁止各处手抄常量。
- **为什么**：像素对账（P1-4）要成立，前提是「同一段文本在两出口算出同样的行数」。没有单一真值源，diff 一红就分不清是渲染差还是断行差。
- **落点**：新增 `scripts/measure-metrics.py`（fontTools 读真字宽）→ `assets/metrics.json`；`export-pptx.py` / `preview-template.html` 改为读它。
- **验收**：`check-fonts.py` 增加一条——主题声明字体必须存在于 metrics；人为改一个 `adv_cjk` 后该闸必红。
- **在线/降级**：纯本地。断网无影响。

### P0-2 每式声明 `c_fallback`

- **做什么**：`assets/layouts/_families.json` 里给 39 式逐式加 `c_fallback`，值是 12 页型的组合（如 `figure`+`bullets`+`kpi`）及一句降级说明；`export-pptx.py` 走降级时打印并在 deck manifest 写 degradation 记录。
- **为什么**：这是本轮最该先做的一条。现在 B 能画的式，C 悄悄画不出来或画成另一件事——**静默失败**，正好撞在本库最忌的那条。
- **落点**：`_families.json`、`check-layouts.py`（新判：非空、目标∈12 页型、39 式全覆盖）、`export-pptx.py`。
- **验收**：`check-layouts.py` 对「缺声明 / 目标越界 / 空数组」三种情形分别报红；随便挑 3 式强制走 C，manifest 里能看到降级六字段。
- **在线/降级**：纯本地。

### P0-3 50 版式当结构语料（不进视觉）

- **做什么**：只从 ppt-studio 抽**结构事实**——每版式的槽位数量与类型、图文面积比、层级深度、结论带位置、页脚/编号位置，落 `references/layout-corpus.md`（50 行表）。再用它做 `pick-recipe.py` 的回归金样本：给「内容结构签名」→ 期望族/式，量映射准确率、列无解项。
- **为什么**：它的版式铺得比我们宽，正好当探针，照出 17 族 39 式的覆盖缺口；无解项就是该补的式或该调的参数。⛔ 不取配色、字体、装饰、页眉页脚家族、文案、代码——只取不受版权保护的抽象结构。
- **落点**：`references/layout-corpus.md`、`references/layout-corpus/eval-50.json`、`scripts/check-recipe-coverage.py`；`ATTRIBUTION.md` 记一行「结构事实，未复制表达」。
- **验收**：跑一遍 eval，输出 `命中 x/50、无解 y、误配 z`；连续两版差异可回归。
- **在线/降级**：语料一次性抓取需在线；抓完入库，之后纯本地。

### P1-4 C/B 逐页像素对账（officecli）

- **做什么**：新增 `check-pixel-parity.py`。C 侧用 `officecli view deck.pptx screenshot --page N --screenshot-width 1600 --screenshot-height 900 -o c_N.png`；B 侧用现成 `render-png.sh all`，把 1920×1080 归一到 1600×900；逐页算差异像素占比。
- **判据（防红灯疲劳）**：只报三类——① 文本重新断行（行数差）；② 字号被缩（文本 bbox 高度差 >8%）；③ 遮挡位移（重叠面积 >3%）。全页差异像素 >2% 才进入这三类细查。白名单：`equation` 形状、渐变与 wash 布尔形状、图标、缺字替换。
- **附加闸**：`officecli view issues` 的 `low_contrast` / `picture_aspect_distorted` / `preset_adjust_refused` / `picture_clipped_by_line_spacing` 直接 FAIL，不进容差。
- **它不能替代**：PowerPoint 原生排版（本机无 PowerPoint，officecli 走 HTML 渲染路径）、人工眼检。
- **实测坑（必写进脚本注释）**：officecli 的 HTML 预览**不绘制 OMML**——写进去的公式会渲染成一段原始 LaTeX 文本，还会与同坐标的标题重叠。所以 equation 必须白名单，否则每页必红。
- **落点（拟）**：`check-pixel-parity.py`、`_officecli.sh`（定位二进制 `~/.local/bin/officecli`，不在 PATH）。
- **验收**：拿 `examples/pptx/wash-sample.pptx` 做基线应全绿；手工把某页字号调 1pt，三类里至少一类报红。
- **在线/降级**：本地二进制约 30MB，一次装好即可脱网；未装则整支闸 SKIP 并打印（不许静默跳过）。

### P1-5 公式：一源两出（B 出 SVG，C 出 OMML）

- **做什么**：plan 里写 LaTeX（`$$…$$`），构建时一个源出两份：B 侧用 MathJax `tex2svg` 内联 SVG（路径化、无字体随包、Apache-2.0）；C 侧 `officecli add /slide[N] --type equation --prop formula="…"` 写原生 OMML（PowerPoint 里可编辑）。
- **许可结论（已核实）**：KaTeX 代码 MIT 但其字体 OFL 1.1 带保留字体名；Computer Modern 公共领域；Latin Modern GUST 许可；Libertinus Math / STIX Two Math / CMU 皆 OFL。**没有真正 MIT 的成熟数学字体**。走 SVG 路径后仓库只需留 `NOTICE`，不必随包任何字体文件。
- **为什么**：这是本库唯一的硬缺口（全库零公式代码）。不引外部 TeX 引擎（隐性 CDN + 字形许可），而是把 TeX 排版结果**固化成路径**。
- **闸**：公式编号连续；每个符号在图注符号表出现；OMML 回读 LaTeX 与源归一化后一致（实测 `\sum_{i=1}^{n}x_i` 回读成 `\sum_{i=1}^n x_i`，差一个空格属正常，比较前归一化）。
- **落点（拟）**：`math_render.py`、`assets/formulas/<sha>.svg` 缓存、`export-pptx.py` 的 equation 后处理段。
- **在线/降级**：MathJax 构建时需 Node（在线默认可用）；无 Node 时读 `assets/formulas` 缓存命中即出，未命中则降级为等宽文本并在 manifest 记 `formula_fallback`。

### P1-6 图局部放大 `inset`

- **做什么**：plan 支持 `inset: {src, crop:[x,y,w,h], callout}`。B 侧加一个 `figures` 变体（原图 + 放大框 + 引导线）；C 侧用 `crop_left/top/right/bottom` 而不是自定义几何。
- **为什么**：论文/技术稿的高频需求，且两出口都能真做到，不是 PPT 专属。
- **闸**：裁剪区非空、纵横比与声明一致（沿用 G10 的 ≤0.5%）、有效分辨率 ≥96dpi。
- **在线/降级**：本地。

### P1-7 paper→deck 抽取（在线，显式开关）

- **做什么**：`paper-extract.py`（拟新增），输入 PDF，输出 `extraction.json`（图表区域、图注、公式、每节结论句、作者年份）。在线默认走多模态 LLM 读版面；必须显式传 `--allow-egress` 才外发，否则只跑本地路径。
- **断网降级**：`pdftotext` + `pdfimages` 做纯本地抽取，质量降级但**明说**，manifest 记 `extract_mode: local`。
- **纪律**：只抽不改写，禁止模型补数据、补结论；抽取结果与原 PDF 页码一一对应。
- **落点（拟）**：`paper-extract.py`、`paper-extract.md`（落 references/）。

### P2-8 defense 页序（只进页序，不新族）

- **做什么**：在 `references/archetypes.md` 的 `research` / `review` 各加一个 `defense` 页序变体（封面 → 一句话贡献 → 方法 → 关键图 → 局限与反驳 → 备份页），完全复用已有族与式。
- **为什么**：答辩场景页序有硬约定，但这不是新视觉需求，加族只会稀释词汇表。
- **验收**：`check-layouts.py` 校验页序引用的族/式均存在；run 一份答辩 plan 走通三出口。

### P2-9 ICONS 许可登记（在线取图，不随包）

- **做什么**：`assets/icons/` 下建 `manifest.json`（拟）记 `lucide 名 / ISC / 源 URL / 取图 sha`；构建时在线取，命中缓存直接用。
- **断网降级**：图标位不显示，正文排版不塌（预留同尺寸空位），manifest 记降级。
- **闸**：页面用到的每个图标名必须在 manifest 里；未登记即红。

### P2-10 参考 pptx 反解 token

- **做什么**：`extract-tokens.py`（拟新增），用 `officecli get` / `query` 读客户参考稿的主题色、字体、字号、版心边距，产出 `tokens.json` 供主题对齐。
- **纪律**：只读 token，不复制版式几何、不搬母版。
- **在线/降级**：本地。

### P2-11 39 式整册总览 + contact sheet

- **做什么**：`overview-sheet.py`（拟新增）生成 `layout-overview.png`（拟，落 references/；39 式各一页缩略，`--grid` 拼图）。目的是让人一眼看出族间是否撞脸——现在只能靠读代码想。
- **落点（拟）**：`layout-overview.png`（落 references/），随版本更新；`check-layouts.py` 判图存在且非空。

---

## 四、明确不吸纳

- **COM 驱动 PowerPoint 作必需依赖**：只可作可选旁证（Windows 上跑一次 contact_sheet），不能进 CI 主链。
- **auto-fit 缩字号**：与「不缩字号、真断行」直接冲突，反面教材。
- **每 deck 一段 build.py**：与本库 plan→三出口的模型不兼容，回流即失控。
- **27 主题×15 皮肤当资产**：换色不是能力，材质与 wash 布尔才是本库的护城河。
- **1850 图标随包**：体积与许可审计成本都不划算，登记制足够。
- **50 版式当视觉模板**：只取结构，见 P0-3。

---

## 五、顺序与依赖

先做 **P0-1 → P0-2 → P0-3**：metrics 是后面一切对账的地基；c_fallback 是当下最刺眼的静默失败；语料跑完才知道要补哪些式（反过来决定 P1-6 要不要做）。

P1 三条可并行：像素对账（依赖 P0-1）、公式（独立，最缺）、inset（独立）。
P1-12 / P1-13（第七章，私信视频补录）各自独立，都吃 `check-fit` 已有的 bbox 管道，可与 P1 并行。
P1-15～P1-17（第八章）里，P1-16 与 P1-17 吃现成管道（形状/`check-morph`），可插队；P1-15 要动 plan 语法，放到 P1 末。
P1-19 / P1-20（第九章，Fable 5.2 审美视频）：P1-19 吃 `check-morph`/effects 现成管道，P1-20 纯 CSS 闸，均可与 P1 并行；P2-21 / P2-22 挂下一轮。
P1-23 / P2-24（第十章，curio-zane 反哺）：P1-23 吃 palette-check 现成管道，可与 P1 并行；P2-24 挂下一轮。
P2 挂到下一轮，不阻塞。

---

## 六、评审留痕

| 席 | 通道 | 模型 | 状态 | 关键贡献 |
|---|---|---|---|---|
| 一 | perch auto | Qwen/Qwen3.6-35B-A3B（wandb） | 出稿 47s/1464 字 | 判「50 vs 39 数量不可比」；判像素 diff 不可作第二真值源 |
| 二 | qoder 桥 :8993 | deepseek-flash | 出稿 73s/2092 字 | 判「公式不引外部 TeX 引擎」；COM 降为可选 |
| 三 | mcode / relay :8994 | MiniMax-M3 | **缺位** | 三次 502/超时；中继健康、上游不通 |

第三席缺席，故本清单在「公式是否该走 OMML」这一条上少了独立复核——该条依据是本机实测（写入成功、回读一致、预览不渲染），非评审意见。

---

## 七、私信视频补录（2026-11-26）：两条排版视频出的三条增量

来源：B站私信，作者「壹阅不会做PPT」两条，**均无 AI 字幕**，经硅基流动 XingChenASR-V3.2 转写——BV1q5QxB8E7m《别为好看排版，要为「被看见」而设计》2:22；BV1adkjBMEK5《PPT图片排版指南》1:55。判读与转写落 `本地AI通道/_素材-20261126-私信两条PPT/`。

### P1-12 把「视觉权重」从散文准则变成判据（F 型阅读）

- **视频主张**：阅读路径是 F 型——横扫顶部 → 下移再横扫 → 沿左侧竖扫；左侧与上方权重更高；多文字页的正解不是花哨，而是「少量多次」，用强断点把一次阅读拆成多次扫描。
- **现状**：`references/design-guidelines.md` 只有一句「一页一个焦点」，是话，不是量具——拦不住「装饰抢焦点」「一片等权重文字」。
- **做什么**：① `reading-weight.md`（拟，落 references/design/）记 F 型分区与权重次序（左>右、上>下、标题区/副标题区/正文区/图证区的权重档）；② 每族在 `_families.json` 增 `focus_zone`（四分格主区带）；③ 新增 `check-focus.py`，复用 `check-fit` 已有的 bbox 管道，按「面积×字号×对比度」估权重，判三条——**单页最大权重块落在声明主区**；**装饰元素权重 ≤ 主内容 30%**；**多文字页正文块 ≥2 且单块 ≤90 字**。
- **落点（拟）**：`reading-weight.md`（落 references/design/）、`_families.json`、`check-focus.py`。
- **验收**：把某页主图挪到右下、把装饰线加粗到抢眼、把正文并成 300 字一块——三种改法各自必红。
- **在线/降级**：本地 Chrome 量，无影响。

### P1-13 图片边缘归化（四式声明 + 蒙版/抠图）

- **视频主张**：割裂感全在「锋利的边缘」。四步解法——① 色块承接，图与色块**轮廓一致**；② 色块**压**在图上调透明度，只剩一条边；③ 整页当色块，图贴边出血；④ **抠图**去背。反面用法是故意留硬边做**冲突**。
- **现状**：本库有 `image-bleed` / `full_bleed_pic`，但没有「边缘处理」这个维度，也没有抠图位。
- **做什么**：plan 里每张图必须声明 `treatment: block|scrim|bleed|cutout|plain`，`plain` 只允许出现在声明 `conflict:true` 的页。B 侧四式各一套 CSS；C 侧 `block`/`bleed` 用 `crop_*` ＋ 同轮廓形状，`scrim` 用叠加半透明形状（⚠️ python-pptx 无 alpha API，须 XML 注入 `alphaModFix`，注入不顺则降级为无蒙版并在 manifest 记），`cutout` 走位图预处理（在线 mediakit 去背，断网跳过并声明）。
- **闸**：`check-image-treatment.py`——每图有声明；`block` 轮廓差 ≤2px；`scrim` 不透明度 ∈[0.35,0.75]；`cutout` 资产须在 `check-bitmap-assets` 登记且为透明底 PNG；`plain` 只出现在 conflict 页。
- **验收**：普通页插一张硬边 `plain` 图必红；`scrim` 调到 0.9 必红。
- **在线/降级**：block/bleed/scrim 纯本地；cutout 需在线去背，断网时降级为 `plain` 并打印。

### P2-14 场景图四套路（样机/叠放/底座/上墙）

- **视频给的现成套路**：截图套**样机**、文件**叠放**显厚度、证书加**底座**、成果照片**上墙**。
- **做什么**：作 `figure` 的变体参数 `scene: mock|stack|plinth|wall`，**不新增族**；B 侧先行，C 侧降级为「单图 + 阴影/叠层」两态。
- **闸**：每个 `scene` 必须能经 P0-2 的 `c_fallback` 落到已有页型，声明不出即不许加。
- **在线/降级**：本地；样机壳资源若靠在线取图，断网降级为无壳单图。

---

## 八、私信视频补录之二（2026-11-26）：四条方法论

来源：同一私信通道最新四条——布白PPT《PPT 就是填格子》（1:26，AI 字幕）、《PPT里放表格你崩溃过吗？》（2:58，AI 字幕）；壹阅不会做PPT《平滑切换入门指南》（2:40，ASR）、《数据包装》（2:02，ASR）。转写与判读落 `本地AI通道/_素材-20261126-私信四条PPT方法论/`。这四条不评版式，评的是**讲法**。

### P1-15 「一格一页」：一个论点可占多页，但一页只做一个动作

- **视频主张**：学会内容分段、每段加点缀、配张好看的背景，成品照样丑——那是把文字塞进格子的**空间思维**。讲是**依次展开**的过程：「三秋之半」要展开，就该单独占一格＝一页，甚至几页；时间线若只是把字堆在轴上，仍是空间思维。
- **现状**：`check-prose.py` 已有 P7「一页多主张」（因此/所以 ≥2）、P8 卡 30–260 字——但**一页就是一个单元**，没有「一个论点拆多页」的表达位，也没有「轴点必须可排序」的判据。
- **做什么**：① plan 增 `point: <id>` 与 `beat: <stage>`，同 `point` 的页必须连续、`beat` 不重名；② 时间线/进度条页要求 ≥2 个**可排序轴点**（日期或阶段词），否则判为装饰；③ 新增 `check-beats.py` 判这三条。
- **落点（拟）**：`check-beats.py`、`references/prose-gate.md`（补 P10/P11）、`export-pptx.py` 的 timeline 页型。
- **验收**：把同一 `point` 的三页插到别的章节必红；时间线页只写「很早/后来/现在」也红。
- **在线/降级**：本地。

### P1-16 图表强调靠「制造差异」，不靠激光笔

- **视频主张**：柱图——同尺寸异色块盖住要强调的柱；复制多页挪位置逐条强调；或两个大矩形盖住其余、调成背景色加一点透明＝弱化。饼图——可分离扇区，但文字空间小且不均匀，比例本就只是示意，不如换能均匀排列的表达。表格——「尽量别放」，非放不可要「既能看又能讲」。
- **现状**：`chart` 页型只有 bar|line|pie|radar，**没有「强调」这个参数**；`table` 页型无行列入闸。
- **做什么**：① `chart` 增 `emphasis: {target, mode: highlight|mask}`，B 侧走 CSS，C 侧用同尺寸形状遮盖（与 P1-13 的 scrim 同管线）；② `check-chart.py`——饼图扇区 >6 或单扇区 <5% 必须换 bar/stacked；每张图必须带 takeaway 句；③ `table` 上限 6 列 × 8 行，超出必须拆页或转图。
- **落点（拟）**：`check-chart.py`、`export-pptx.py` 的 chart/table 段。
- **验收**：造一个 9 扇区饼图、一张 10 行表、一张无 takeaway 的图，各自必红。
- **在线/降级**：本地。

### P1-17 Morph：把「配对」扩成「克制」

- **视频主张**：平滑自动识别两页相同元素做补间，只需改同一素材在别页的状态；**相同部分保持不变**——所以可把补充说明放在**页面外**滑进来；它能让整 deck 摆脱碎片化叙事；但动效必须**准确且克制**，只承载变化与趋势。
- **现状**：`check-morph.py` 已判 altContent 包裹、`p159` 前缀、`dur` 范围、跨页同名配对（「声明了没生效」）。缺三样。
- **做什么**：① 增 `purpose: continuity|emphasis|trend` 声明，无声明不许挂 morph；② 支持**画外区**（负坐标/超画布）作补充说明位，并把它们列入像素闸白名单；③ 配对后比对 shape 类型与文本指纹——只许改几何/样式，不许换对象。
- **落点**：`scripts/check-morph.py`、`check-pixel-parity.py`（拟，白名单）。
- **验收**：两页挂 morph 却换了图标对象 ⇒ 红；画外元素被像素闸误判 ⇒ 白名单生效。
- **在线/降级**：本地；**播放效果仍只有真 PowerPoint 能核验**，这条声明继续挂着，不靠闸冒充。

### P2-18 KPI 数字呈现规范（含诚实边界）

- **视频主张**：位数堆叠造体量感；大字＋千分位可把小数字藏起来；数字＋单位显低调；放大数字缩小单位最有张力；把结论放在最显眼处，替观众决定「该看哪里」。
- **红线**：同一数据换表述（「客户流失」→「客户结构优化」）作者自己说「别学」——**不吸纳**。
- **做什么**：`kpi` 页型立规——一页一数（大数＋单位小字＋口径注＋source）；同 deck 内同一指标的小数位与单位一致；`check-numeral.py` 判格式与口径声明。
- **闸**：`check-doc-claims` 仍是数字唯一真值，本项只加**呈现**规范，不加口径豁免。
- **在线/降级**：本地。

---

## 九、私信视频补录之三（2026-11-26）：Fable 5.2 审美视频的四条

来源：B站私信最新卡——划水的青蛙OwO《Claude Fable 5.2 的审美为什么断档的强？》（BV12ZWi6kEdF，27:18，AI 字幕 789 段）。判读与字幕全文落 `本地AI通道/_素材-20261126-Fable52审美与反哺/`。视频引 Anthropic 四项公开工作＋Kimi/智谱/腾讯/亚马逊四篇论文＋UP 自有 40+299 次看图日志＋VideoBench 239 条轨迹。本章四条均**待教师执行**，本轮只入清单不动代码。

### P1-19 动效开场审计（前 20% 空窗＋提前入场）

- **视频主张**：抽帧位置决定成败——60% 位置抽帧全绿，前 20% 才暴露空终端/空表格；黄金律是「先让观众认出对象，再让它变化」，主体提前约 1 秒入场、动作与解说关键词同步。看图张数与成片质量相关 −0.07，多截不补观察遗漏。
- **现状**：`check-morph.py` 判配对与 dur 范围，effects 卷管曲线与令牌，**没有「开场空窗」这个时间维判据**；网页件入场动效无人查前段。
- **做什么**：新增 `check-entrance.py`，吃现成渲染/截帧管道：对每个声明的入场动效抽前 20% 时段帧，判两条——① 核心主体在动作开始前已入场（入场 delay ≤ 动作 delay，差值建议 ≥0.8s）；② 开场帧里核心对象可识别（非空容器/纯背景）。声明走 plan 的 effects 字段，不新增族。
- **落点（拟）**：`check-entrance.py`、`references/effects-lens.md`（补「开场」一节）、`check-morph.py` 白名单联动。
- **验收**：造一个「容器先淡入、内容 1.5s 后才出现」的入场必红；主体提前入场的正例必绿。
- **在线/降级**：本地 Chrome 截帧；无 Chrome 时整支 SKIP 并打印（不许静默跳过）。

### P1-20 主题硬数字约束（反分布收敛）

- **视频主张**：Anthropic 约 400 token 的前端 skill 用硬数字约束打破安全默认——禁 Inter/Roboto 类安全字体、字重对比 100 vs 900、字号跨度 ≥3 倍、分层背景；约束修得好＝调用问题，修不好才是真能力缺口。
- **现状**：9 瓦作各取真实地点配色材质，已是反收敛路线；但主题声明里**字重/字号跨度没有硬数字闸**，`check-theme-colors.py` 只管色。
- **做什么**：主题 CSS 增声明位 `--weight-span`（最细与最粗字重差，建议 ≥400）与 `--size-span`（最大最小字号比，建议 ≥3）；新增 `check-type-contrast.py` 判两值＋「正文与标题字重差 ≥300」；瓦作缺声明记 FAIL（沿用九件 BAR 的「兜底不算交付」口径）。⛔ 不点名禁某款字体（本库字体自托管、许可已登记，与 Anthropic 禁默认字体的处境不同），只卡跨度。
- **落点（拟）**：`assets/themes/*.css`、`check-type-contrast.py`、`references/dimensions-typography.md`。
- **验收**：把某瓦作字重全调成 400 必红；字号跨度调到 2 必红。
- **在线/降级**：纯本地。

### P2-21 视觉表达判据（抽象概念选具体对象，⛔ 标题卡片堆砌）

- **视频主张**：Fable 把抽象概念写成具体对象（账单/卡片/动作序列），Opus 倾向标题卡片＋信息过载（把设计题做成科普课件）；视觉表达是独立能力，不是文案能力。
- **现状**：`check-prose.py` 管字数与主张数，`design-guidelines.md` 有「一页一个焦点」，**没有「抽象概念须有具体承载对象」这条版式判据**。
- **做什么**：`references/design-guidelines.md` 补一条——纯抽象名词页（无图、无具体对象、只有标题＋ bullets）须声明 `carrier`（承载对象：图/表/实物隐喻/动作序列），无声明的抽象页进人工眼检清单；与 P1-15 的 `point/beat` 联动，⛔ 不新增族。先散文准则＋眼检清单，攒够误报样本再升机判（沿用 P1-12 的「话→量具」路径）。
- **落点**：`references/design-guidelines.md`、`references/content-rules.md`。
- **验收**：一份纯标题卡片 deck 进眼检清单且逐页列出缺承载对象处。
- **在线/降级**：本地。

### P2-22 「梁架先立」外部佐证登记

- **视频主张**：视觉构思在首版代码几分钟内定型，后续截图循环改不动骨架；故须先锁视觉骨架、开场与最复杂段先渲染短样片，再写全量（UP 四条硬规则之首）。
- **现状**：本库「梁架先立，瓦色后施」（README 题诗）与 workflow 的骨架先行步骤**已是同构做法**，但无外部佐证记录。
- **做什么**：`SELFTEST.md` 或 `references/workflow.md` 骨架步骤旁注一行外部互证（BV12ZWi6kEdF，2026-11-26 读片），并把「首板样片」显式化：骨架定后先出开场页＋最复杂页两页样片过目，再铺全册。⛔ 不改三出口架构。
- **落点**：`references/workflow.md`、`SELFTEST.md`。
- **验收**：workflow 样片步骤可勾选；佐证行带 BV 号与日期。
- **在线/降级**：本地。

---

## 十、curio-zane 反哺（2026-11-26）：两条

来源：本库姊妹 skill `curio-zane`（琚珍CurioZane）的 page-layer / deck-backport / 动效层实测（作业纸 deck 11 轮手动反馈回灌）。判重：介质定档＝本库三出口架构已同构（geometry-exits），不搬；纹理≠光照＝透镜卷「为什么不是 blur」已部分覆盖，不搬。下列两条为本库真缺，**待教师执行**。

### P1-23 光与字色同批改（换底必复核前景）

- **curio-zane 主张**：光与字色是一组，必须同批改。反例（deck 初版实测）：浅色页 62% 顶光直接用在绿毡页，上半部洗成近白、米白字消失。
- **现状**：`palette-check.py` / `check-theme-colors.py` 判色板自身成立，**没有「换背景/光照/材质须同批复核前景对比度」这条变更耦合规则**；瓦作换底时前景色可能静默失配。
- **做什么**：`references/palette-check.md`（或 workflow 换底步骤）补一条——凡改瓦作背景／顶光／材质，同批必须重跑前景对比度（正文 ≥4.5、大字 ≥3），⛔ 只改底不核字；深色档顶光与字色绑定声明（换底即换字色）。先散文准则＋变更检查清单，攒够误报再升机判。
- **落点**：`references/palette-check.md`、`references/workflow.md`、`scripts/check-theme-colors.py`（联动）。
- **验收**：造一个「浅底深字瓦作直接把底换成深毡、字色不动」的变更必红；同批改字色的正例必绿。
- **在线/降级**：纯本地。

### P2-24 材质重量排序转场时长

- **curio-zane 主张**：四档材质共用一根弹簧，手感差异全交给时长（纸布毡 280ms／木 200／皮革 170／金属石 140），首帧进度与重量严格同序；旧手调曲线越重的料起步越慢 6.4 倍，与直觉相反。
- **现状**：本库九瓦作各取真实地点配色材质，转场 dur 走 `check-morph.py` 范围判，**没有「时长按瓦作材质重量排序」这条判据**；全册同 dur 不报错。
- **做什么**：effects token 声明位补材质档（轻/中/重），转场 dur 按档取值且首帧单调；`check-morph.py` 增一条跨页单调性断言（重材页转场不得比轻材页起步更慢）。⛔ 不新增族，挂既有 effects 字段。较弱（幻灯片转场材质重量是隐喻），列 P2 攒样本。
- **落点**：`references/effects-lens.md`（或 base.css token 卷）、`scripts/check-morph.py`。
- **验收**：造「石质瓦作转场比纸质瓦作起步慢」的册子必红；按重量同序的正例必绿。
- **在线/降级**：本地 Chrome 截帧；无 Chrome 整支 SKIP 并打印。
