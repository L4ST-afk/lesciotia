# Changelog

[中文](CHANGELOG.md) · English

> This repo carries no separate version number; see the README for the current main state. This log records date sections per push batch; a dated section is the state of main at that time.

## 2026-12-02

### Yinxiang Cheng palette and gradient follow a dark volumetric-light reference (user request)

- **Reference**: a dark stage image — magenta/violet spreading at the centre, coral-orange sweeping in from the lower left, a sliver of teal at each edge. No image is used as a ground; only its colour family and light direction.
- **`--accent-2` `#57c8ff` → `#4fd2e8`**: phosphor cyan steps toward the teal edge light (H200 → 189, 11.3:1 on `#04070c`), 44° of hue and 10.9 L* from phosphor green, outside the ambiguity band.
- **`--warn` `#a678f0` → `#c04bd8` prism magenta**: the old blue-violet sat a step away from the reference's magenta; alert chips and glass chamfers now use it.
- **`--bad` `#ff6f91` → `#ff6b5e` coral red**: the REC dot and error marks take the coral beam from the lower left.
- **`--grad` rebuilt as one beam**: amber `#e08a34` → coral `#df6053` → magenta `#b03a8e` → deep violet `#5a2a86` (oklch interpolation, L* 65 → 57 → 45 → 28, monotonic); segments 3 and 4 of `--bars` follow. Teal stays an edge light only — inside the gradient it would turn the beam into a four-colour rainbow.
- Preview palette label 棱镜紫 → 棱镜洋红; the `--good` swatch, mislabelled 水光青绿, is corrected to 荧光绿; slice and 15 material tiles regenerated.

### cloud white becomes flag red (user request)

- **`--accent-3` moves from `#cbd5dd` cloud white to `#c8322c` flag red**, sampled by eye from the flag the Chang'e lander unfurled on the Moon (the photo's flag face reads `#f45e56`, L*59.8). That brightness collides with Earth blue at L*57.5 on the greyscale ladder, so it is deepened to L*45.3 / C0.612 / H2°: 3.8:1 on `#05060a`, 4.6:1 under paper-white type, 12.2 from blue, 24.0 from green, ΔH 46° from yellow. The four now sit at L* 45 / 57 / 69 / 85 with no ambiguous pair.
- Follow-through: `.card-accent` top rule and `.cp-alert` shadow move from warm yellow to flag red; the preview palette and guide copy follow. Red stays on 1px edges, card-top rules and small alerts — never a page ground, never a large gradient.

## Lesciotia · Change Log (earlier batches)

`[中文](CHANGELOG.md) · English`

This file starts on 2026-11-24. The five earlier commits are backfilled from their commit messages.

### naming detail retired

- **`references/naming.md` removed**: textual variants and unverified dates are dropped; the README keeps the pavilion's source, its calligrapher and one line on the Latin slot. `SKILL.md` points accordingly.
- Added `alt` text to ten palette screenshots in the README.

## 2026-12-01

### Unreleased (2026-12-01 — eleventh theme, "Yinxiang Cheng")

- **Added `assets/themes/yinxiang-cheng.css` (音像城 · Audio & Video Ctr, "Screen Hall")**: the CRT-on look of the Tianmingdu Aurora web GUI turned into a layout theme — phosphor type, 1px/3px scanlines (α≤.05), caustic water-light along the lower edge, 1px prism edges. No tubes, speakers or remotes are drawn; no rainbow fills or rainbow type.
- **Fonts internalised**: display `ShanWeiZhouHei 16` (6,751 glyphs / 358 KB) and body `RenOuFangSong 16` (7,543 glyphs / 605 KB), both SIL OFL 1.1 with `OFL.txt` shipped, registered in `assets/fonts/FONTS.md`, and `measure-metrics.py` re-run (fonts=14). Family names use the Latin name-table strings only — Chinese aliases in the fallback chain would silently drop `local()` and fail gates F4/F7.
- **Palette closed to two brand hues**: `--accent #57C8FF` (L*76.4) and `--accent-2 #A678F0` (L*59.7), ΔL*16.7; amber `#FFB257` and head-red `#FF6F91` moved to `--warn` / `--bad`. The first draft put cyan and amber on the same L* (ΔL*1.9) and was rejected by the greyscale check.
- **Pipeline wiring**: `gen-theme-preview.py` gained `YINXIANG_OVERRIDE` plus its branch; `check-preview-sync.py` registers the palette, guide lexicon (screen / water light) and nine `.yx-*` material owners; `export-theme-textures.py` gained `THEME_MATERIAL_WORDS` for per-theme vocabulary (phenomenon materials stay out of the global list) and exports 10 tiles; preview page and slice `docs/themes/yinxiang-cheng.png` generated.
- **Counts 10→11** across `SKILL.md`, `README.md`, `ATTRIBUTION.md`, `references/path-b-html.md`, `references/styles-unified.md`, `assets/themes/README.md` and the cover pill; `check_doc_claims.py` passes all 540 checks.
- **Two follow-ups (same pass)**: the caustic swatch got a circle-fitted variant `.yx-caustic-disc` (an 76px disc cannot hold the full-width caustics; ring pitch tightened to 5/6/13px with a brighter core), while `.yx-caustic` stays the full-page original and the material-owner table follows; the nav's current item became an amber outline plus a solid dot (the solid fill is reserved for the primary button; the dot lives on `::before` because `::after` is this theme's 1px prism ring, and `inset:0` would stretch it into an edge); and the name gained its subtitle, written out as 「音像城 ｜ 荧屏厅印象（Audio & Video Ctr · Screen Hall）」, matching the Wanhang Ferry phrasing.
- **Primary/secondary swapped (2026-12-01, per request)**: tungsten amber is now `--accent #E08A34` and phosphor cyan became `--accent-2 #57C8FF`, with prism violet taking `--warn`. The filament amber `#FFB257` is deliberately not used as primary — it sits on the same L* as the cyan (ΔL* 1.9, an automatic greyscale failure); the deeper tungsten `#E08A34` (L*65.2) is ΔL* 11.2 away. Follow-through: primary button and bar gels go tungsten, category tags move to the secondary cyan, `--accent-ink` becomes `#1B1206` (6.9:1 on amber), `--grad`/`--divider-accent` re-ordered, palette copy, MINI_SPEC and the `CATEGORY / PHOSPHOR` and `SELECTED / TUNGSTEN` caps updated.
- **Primary button rim (2026-12-01, reported)**: the solid amber button carried the multicolour prism ring (its conic gradient includes cyan and violet), so the rim read as a different palette. Fixed by narrowing `--accent`'s ring to a same-hue spectrum (amber → cream → tan); the spec-card primary is a `.pill`, not `.pill-accent`, so its cyan border and ring were warmed up too. From here the prism ring belongs to glass and ghost pieces only.
- **Pitfalls**: the preview override's `.board>*{position:relative}` overrode the template's absolute `.guide-panel` (same specificity, later in cascade) and dropped the panel into flow — `position` must be restated in the override. Dark material discs were lifted (scan, vignette, sea, carbon) and `.mats` widened to 9 columns, since the template ships 8 and the ninth wrapped.

- **Tape layer (third pass, 2026-12-01 — after ZZZ and VHS-cassette vocabulary)**: ZZZ turns a video store into a level board (one CRT per cell, story files as a shelf of cassettes, tab strips with OSD overlays); VHS offers five reusable "broken" cues — tracking band, chroma misregistration, interlace combing, oxide dropouts and no-signal colour bars. Only what typography can borrow was taken: six tokens (`--tracking`/`--chroma`/`--interlace`/`--dropouts`/`--bars`/`--label-paper`), three materials (`.yx-bars`, `.yx-tracking`, `.yx-label`) and four components (`.label-tape`, `.osd`/`.osd-play`/`.osd-tc`, `.card-tape`). Rules: the tracking band is one band, not a filter layer (`background-size:100% 30%` with hairline cyan/red bleed at both edges); colour bars are a placeholder only (never a background, never a divider); category tags became cassette-label stickers (`.tag-chip` and the guide card's `.tag` alike — cream ruled paper, amber edge, slight tilt), while states and buttons keep the original vocabulary. Two preview changes: the guide footer is now a stopped OSD (`▶ PLAY 00:12:04`, tabular figures so it does not jitter), and the material strip grew from nine to twelve discs in one row (`repeat(12,1fr)`, 66px). Pitfall: the column-widening replace hit Guanghan Avenue's `.mats` block first; restored there (still 9 columns / 76px).

- **New mechanism: a theme is a craft, not a palette (2026-12-01, round 5).** A theme must now answer three things — material, vocabulary, and **form** (how components are rebuilt by that material). The check is a "nine-family statement sheet": buttons / nav / tags / cards / meters / tables / quotes / rules-and-page-numbers / material swatches, each needing at least one rule that actually changes form (radius, border, shadow, background construction, tracking, padding, clipping). Colour-only rules are flagged as "skin only".
- **New `scripts/check-theme-bespoke.py`**: counts form-changing rules per family per theme, prints an 11×9 matrix; three verdicts — `MISS` gap (warn), `SKIN` colour-only (warn), `FAIL` regression against the baseline (red ratchet). Baseline lives in `assets/themes/.bespoke-baseline.json`; `--write-baseline` is only for after a family is genuinely finished.
- **Measured baseline is the work order**: nav 0/11 and tables 0/11 across the whole library (still stock `layouts.css`), quotes 9/11 but mostly "bigger type + a vertical rule"; the nav rules in Audio & Video Ctr and Guanghan Ave only touch `color`/`border-color` and are flagged `SKIN`. Fill order: nav → tables → quotes.
- **New `references/theme-bespoke.md`**: the three parts, the nine-family sheet, ratchet usage, the measured matrix, a ten-step onboarding checklist, per-family recipes and four real anti-patterns.
- **Wired in**: a paragraph in `SKILL.md` linking the new volume; `assets/themes/README.md` now allows one baseline file next to the 11 css files and gains a nine-family section; `scripts-inventory.md` registers the script (43 → 44) and inserts it into the "after touching a theme" chain.
- **Trap**: the first nav predicate counted `.deck-header` (page header typography) as navigation, inventing 2 "already stated" entries in 11 themes; narrowed to `.deck-nav/.nav*/.sec-*`.

- **Navigation family completed 11/11 (2026-12-01, round six — first family-wide bespoke pass)**: every theme now has one rule that changes the *form* of the deck nav. Selectors stay on `.deck-nav` so the gate can count them; the shapes follow each theme's material: Century Sq bay-and-joint line (the lane marking stops short of the pillar), Century Ave side-by-side lightboxes (unlit panels keep an aluminium edge and dark fill; the active one lights up with a 22px sodium halo), Guanglan Rd water buoys (capsule with top highlight and a hairline waterline, the active one lifted 2px), Friendship Bldg eave-and-couplet (2px gilded cornice, white-marble underline, two 3px gold brackets around the active item), Qiu R water gauge (brick-joint divisions, the active waterline raised 3px with a second ebb line), Panyu Rd ink cells (shared 2px ink borders, active cell inverted with a 3px hard shadow and zero blur), Fuzhou Rd masthead double rule plus vermilion seal (a 7px seal square above the column rule), Wanhang Fy pencil stroke (2px, −.5°, drawn past both ends, no dividers), Longhua Si tile-eave (3px ash-grey eave band, active eave line overhanging 8px each side), Guanghan Ave survey dashes (1px hard divisions, the active band dashed 6-on / 3-off with a 1px vertical arm), Yinxiang Cheng OSD channel strip (mono type, .22em tracking, 3px scanline bed, the active channel lamp standing up as a 12px phosphor-green cursor bar). Each block carries a "why + never" comment.
- **Family strip in the preview template**: a new `.fams` band (1080×150, measured content 148) sits between board 02 and board 03 and holds a real `.deck-nav`, a three-row `table` and one `.lede.quote`. All three use the themes' own selectors; the template only arranges the box and never writes colour. It is not a fourth board — the three-board skeleton is untouched — and its width stays 1080, so the `<1120` zoom lock still scales the whole page.
- **Guanghan Ave vs Yinxiang Cheng made more distinct (user request)**: (1) `--accent-2` goes from visor gold `#e8b15c` to **sunlight yellow** `#f7d44a` (L*75.7 → 85.7, C 0.678, 14.0:1 on `#05060a`) — visor gold shared the warm-light family with Yinxiang Cheng's tungsten amber, so the two themes both glowed orange; sunlight yellow is the noon sun on the Moon itself, clean and without an orange tail. `--aero-ring-violet`, `--grad` and `.pill-good` follow, and `--warn` steps back from `#ffc857` (only 8° of hue from the new yellow) to warning orange `#ff9a3d`. (2) To pull the four token colours apart on the greyscale ladder, cloud-top blue `#a9cff5` becomes **cloud white** `#cbd5dd` (C 0.298 → 0.071: clouds are not dyed) and sprout green `#2bb06a` becomes `#33c078` (L*63.8 → 69.3); the four now sit at L* 57 / 69 / 85 / 86 and the palette gate went from one `LST` warning to 11/11 clean. (3) Yinxiang Cheng gains a fourth hue, `--accent-3` **phosphor green** `#3bff8e` (H145, L*89.1, C 0.769, 15.3:1 on `#04070c`), shared by `--good` — in this hall "good" means the machine is still running; the old seafoam `#6fe8d2` is demoted to a material token `--seafoam` (caustics and water light only, never status), and the colour-bar segment plus the `.pill-good` gradient follow.
- **Table family completed 11/11 (2026-12-01, round seven — second pass)**: every theme now has one rule that changes the *form* of `table.t`, and none of them keeps the stock `layouts.css` rules: Century Sq stone-slab head (3px lane-marking cap, one deep and one shallow form joint, 4px lane mark at the row head), Century Ave lightbox head (8% sodium diffusion, 2px solid light edge, sodium bar at the row head), Guanglan Rd laminated glass (translucent head with a bright top edge and a thick bottom edge, active row washed by a 105° reflection), Friendship Bldg plaque head (gilded rules above and below a 7% gold wash, 3px gold at the row head), Qiu R brick-joint gauge (two brick joints under the head, a 4×12px tick at each row head, 1px accent waterline under the active row), Panyu Rd ink grid (inset 2px ink frame that costs no layout, inverted head, inner column rules), Fuzhou Rd newspaper columns (3px double rule over the head, column rules, an emphasis rule at the row head), Wanhang Fy pencil restroke (2px head rule plus a 1px offset ghost as the second pass, a short pencil dash at the row head), Longhua Si ash-grey plaque head (ash fill, 1px gold above and below, .2em tracking), Guanghan Ave survey head (a 6-on / 3-off scale under the head, mono type, 3px sunlight yellow at the row head), Yinxiang Cheng OSD channel table (mono .2em tracking, 2px phosphor rule, 3px scanline texture on the active row, 4px phosphor green at the row head). Zebra stripes are gone everywhere — each theme keeps only its own "active row" language.
- **Quote family completed 11/11 (third pass)**: inscription indent plus head and foot rules (Century Sq), lightbox sheet with a solid left light, aluminium edges and a left-side falloff (Century Ave), buoy dot and waterline (Guanglan Rd), eave couplet with a gilded cap and two 3×14px gold drops (Friendship Bldg), left scale rule (Qiu R), ink frame with a 5px hard shadow and zero blur (Panyu Rd), column rule plus a 14px vermilion seal at top right (Fuzhou Rd), slanted pencil stroke (Wanhang Fy), plaque frame with a heavier top rule (Longhua Si), 3px 6-on / 3-off vertical arm (Guanghan Ave), leading 8×12px phosphor-green cursor block (Yinxiang Cheng). Selectors cover both `.lede.quote` and `[data-style="quote"] blockquote`, so the preview strip and `layouts/quote.html` really change; no drop caps — a Chinese quote opening with 「」 would blow the punctuation up into a monster.
- **Family strip upgraded**: the strip's table is now a real `table.t` (it used to be a bare `fams-t`, so the theme's table rules never applied — "bespoke but invisible"); the template moves to three-level selectors (`.fams .fams-row .fams-t` / `.fams .fams-row .fams-q`) so theme form comes in while theme line-height and padding are pulled back; the third column reads "bespoke 11/11" and the caption reads "three families 11/11". Measured strip height stays at 148 against a 150 budget.
- **Gates**: bespoke gate PASS (11 themes, **0 gaps**, 0 regressions, coverage 9/9 across the board); palette 11/11 clean; fonts 0/0; preview sync 0/0; texture gate PASS; doc counts updated; 11 previews, 11 slices and 11 texture sets regenerated; baseline rewritten with all nine families in place.
- **Two traps worth recording**: (1) Qiu R's first draft hung the scale band on `th::after` and relied on `padding-bottom:11px` to make room; inside the strip the th is squeezed to 17px and the template pulls the padding back, so the scale cut straight through the type — scale-like shapes belong at the row head, not inside th. (2) The strip's table must carry the `t` class, or `table.t` never matches and the work is invisible.
- **Gates**: bespoke gate PASS (11 themes, 13 gaps, 0 regressions); palette 11/11 clean (`with_fail 0`, `with_warn 0`); fonts 0 FAIL 0 WARN; preview sync 0 FAIL; 11 previews, 11 slices and 11 texture sets regenerated. `.bespoke-baseline.json` rewritten now that the navigation family is actually done.
- **Two pitfalls**: the strip was first put inside board 02 after `.spec-grid` — that board already holds four rows of 112px cells and had only ~97px left, so the strip was clipped by the board. It is now a standalone band between 02 and 03. Its background was first hard-coded to `#f4f4f2`, which turned the dark themes' light type into white-on-white; it now reads `var(--bg)` — the strip lives inside the theme's own environment.

## 2026-11-29

### Unreleased (2026-11-29 — page contract and layout/change routing)

- **Added `scripts/check-page-contract.py` and `references/page-contract.md`**: one `pages/` source is checked separately for A/B/C: NN/slug continuity, parseable fields, A visuals, B families/styles, C page types and per-style fallbacks, and local refs. Reports carry a source SHA-256 and per-page C routes. Read-only; no second spec, and no substitute for prose, rendering or geometry gates.
- **Look up before adding a layout**: families registry → real family sections and parameters → coverage gate → existing style / parameter / new style. Missing assets, image-backend failure, C fallback and overflow take separate routes rather than a generic error page.
- **Verify by blast radius**: single-page edits, page insertion/removal/moves, whole-deck theme changes, argument changes and tool failures each have a minimum regression scope. Rework uses stable keys; repeatable failures become structural checks and negative fixtures, not a second layout-pitfall source.
- **Regression**: 14 positive/negative cases in `tests/test_page_contract.py`; script inventory 42→43 and References 63→64.

- **Metering layer (2026-12-01, round 4): one gauge per theme.** Bar skins for `.bars` and the preview `.mod-scale` no longer come from the generator; they resolve to the nine `--bar-*` tokens, and each of the eleven themes paints its own gauge with layered backgrounds — drafting rule (Century Sq), lightbox with sodium halo (Century Ave), water-line jelly (Guanglan Rd), terrazzo (Friendship Bldg), water gauge on graph paper (Qiu R), 45° ink hatching in a 2px frame (Panyu Rd), halftone with a letterpress misregistration shadow (Fuzhou Rd), pencil hatching with pooled pigment (Wanhang Fy), eaves-step bands (Longhua Si), a 12px réseau grid behind a 1px metal frame (Guanghan Ave), and a segmented level meter — 7px segments, cyan → tungsten amber → head red by length, ghost ticks on the track (Audio & Video Ctr). The reference is a tape-deck VU meter and a segmented playback level bar (10–12 segments, green/yellow/red zones), not any product's UI.
- **Mechanics changed with it**: `.mod-scale` became `.ms > .tk (track) > i (bar) > i::after (gloss)`; `apply_mod_scale()` is now a no-op with a "do not revive" note; `check-preview-sync.py`'s eighth check now requires the track, bar and gloss declarations to resolve and fails on any `nth-child` tier colour.
- **Hard rules**: `.spec-bar` keeps literal colours and is excluded from this skin; the `.bars` structure in `layouts.css` is untouched — re-skinning means editing a theme's `--bar-*` only.
- **Traps**: 66 `--bar-*` lines were missing semicolons (multi-line values before comments), which silently voided whole token groups; the `.mod-scale` block sat before the "preview-only styles" marker that the generator reads from; `.tk` needed `display:block` for its height to apply.
- **Gates**: colour, fonts, preview sync, doc claims (543 items; `references/` is 65 files, Chinese filenames now matched) and texture export all pass. All 11 previews, 11 slices and `assets/textures/` regenerated.

### Unreleased (2026-11-29 — naming sources tightened, English counts aligned)

- **`references/naming.md` sources rewritten**: the poem's title now follows the 2018 Liu Wenyuan critical edition (Zhonghua Book Company); the *Sibu Congkan* Ming reprint titles it *Zhi Wenzhou*, with a "Yangzi/Yangtse" variant — both readings kept side by side, none merged. "Rebuilt and inscribed in 1964" and "renovated in 2020" are downgraded to unverified; only the attested parts remain (the name comes from Wen Tianxiang's imagery, inscribed by Guo Moruo; the 2020 east-garden renewal only shows the pavilion sits inside the "Luofu snow shadow" landscape). SKILL.md and both READMEs follow the new wording.
- **English counts aligned**: `README.en.md` now reads 41 styles (three places), matching disk (17 families / 41 styles) and the Chinese edition.
- **`references/borrow/` leaves the public tree**: the adoption list names review channels, video IDs and usage scenes — internal working notes. Kept in the master, excluded from the mirror and from the rsync list. `.gitignore` regains `.DS_Store` and `.inksong-cmp/` (back-ports the 2026-11-28 mirror fix).
- **Wording cleanup only**: review-channel and internal-project names in SELFTEST.md, `references/geometry-exits.md` and `references/pptx-hygiene.md` are now neutral; no criterion wording was touched.

## 2026-11-27

### Unreleased (2026-11-27 — disk reclaim: read-only cache inventory + baseline gate repair)

- **New `scripts/cache-report.py`**: zero-dependency, read-only inventory reporting kind / path / size / rebuild evidence / reclaim risk, all computed live from disk (⛔ deletes nothing, keeps no second count as truth). Ignore coverage uses `git check-ignore` when git is present, silently falls back to .gitignore text matching otherwise with one diagnostic line; `--repo` prints the repo-wide pycache view (sorted per skill, broken down by cpython tag). Reclaim commands are printed as suggestions only — executed by a human, never by the script.
- **Inventory findings**: `.venv` (~52M) has a rebuild source in SELFTEST.md §0's pip list, and SELFTEST explicitly requires the venv outside the skill dir — the in-dir copy is legacy, reclaim suggested pending human confirmation. `.inksong-cmp` (~17M) has no generating script referencing it, so regenerability is unproven: size noted, not reclaimed. ⛔ assets/examples untouched.
- **Script inventory catch-up**: `references/scripts-inventory.md` adds 7 scripts previously mentioned only in prose (measure-metrics / metrics / page_types / layout-corpus-extract / check-recipe-coverage / delivery_tier / make-guanghan-tiles) plus cache-report; header count aligned with disk (42). SKILL.md synced.
- **References 62→63**: `references/layout-corpus.md` registered.
- **Borrow-list v3 false-dangling fix**: 19 planned-but-unbuilt landing paths rewritten as "bare filename + (planned)" with a legend (full path = built and checkable); ⛔ the `check_doc_claims.py` criteria themselves unchanged. Doc gate now 512/512 green (25 red at dispatch baseline).
- **Evidence**: `internal-reviews/20261127-disk-reclaim-三席调研与落地.md` (all three seats verified independently: sailor / captain / mate). Per one task card; changes stay in the working tree for human sign-off, ⛔ no auto-commit.

### Unreleased (2026-11-27 — delivery-tier routing: no toolchain, plain-text tier)

> Basis: one task card's — structural-analogy survey and graceful-degradation refit (2026-11-27).

- **Gap**: deck verification had two tiers — `check-fit.py` uses headless Chrome to measure whether type falls off the canvas, and `export-pptx.py` uses python-pptx to produce an editable file; meanwhile `check-deck-sync.py` / `check_doc_claims.py` / `build-deck.py` are pure standard library. There was no router between them: without python-pptx, `selftest.py` stalls in the morph fixture section, and the plain-text tier was never picked up automatically.
- **New `scripts/delivery_tier.py`**: probes Chrome (`CHROME_BIN` → platform defaults → PATH) and whether `python-pptx` imports. Both present → render tier; either missing → plain-text tier, with one line saying "enhancement not enabled: missing X" and the three `RENDER_ONLY` items listed under `lost`.
- **Pillow reported separately**: the render tier needs Chrome plus python-pptx, while Pillow is optional within optional — without it a deck still ships, only the line breaks are not locked. Folding it into the main criterion would turn "can ship" into "cannot ship".
- **One set of truth**: both tiers emit only gate name, exit code and last summary line; the plain-text tier never produces an out-of-canvas pixel count or a break position.
- **Three outcomes reported apart**: `pass` / `findings` / `incomplete` — "could not run" never impersonates "found something".
- **What is lost**: fit F1–F4 (type past the canvas edge or clipped by a rounded corner), editable PPTX and morph same-name objects, and locked line breaks.
- **Untouched**: the semantics of the existing gates, the artifacts under `examples/`, and the 25 prose-reconciliation findings from `check_doc_claims.py` (separate case).

## 2026-11-25

### Unreleased (2026-11-25 — editable-file structural check)

- **Added `references/pptx-hygiene.md`**: eight structural-residue checks for native PPTX on the C exit (H1 shape effects / H2 text effects / H3 out-of-bounds and zero size / H4 empty text boxes / H5 font-size scatter / H6 font whitelist / H7 paragraph residue / H8 bold-italic), counter-example first, each with "how a misread goes wrong / how to check / what to do when it fails". The ideas were taken from the shape-and-text tidying routines inside the decompiled OKPlus 15, but every criterion and every line of wording is rewritten in this library's own terms rather than copying its form logic.
- **Added `scripts/check-pptx-hygiene.py`**: read-only, three exit states (0 no FAIL / 1 has FAIL / 2 missing dependency, unreadable file, or a full-page-bitmap deck judged not applicable); `--fix -o` removes only `effectLst` and zeroes paragraph spacing and indents, leaving geometry, sizes and fonts untouched; `--strict` counts WARN as failure. Measured on `examples/pptx/wash-sample.pptx` (4 pages, 960×540pt): originally FAIL 0 · WARN 10, `--fix` removed 4 `effectLst`, `--strict` exits 1, missing file exits 2.
- **Wired into the gates**: script inventory 30→31, references 60→61, a check command added to the C section of `qa-checklist.md`, and both counts in `SKILL.md` kept in step.

## 2026-11-24

### Unreleased (2026-11-24 — repository skeleton alignment)

- **Added `AGENTS.md`**: commit identity, branches and worktrees, public-file boundaries, keeping both languages in step, and the pre-push check — the same skeleton as the other repositories in this series.
- **Added this file**: this was the only mature repository in the series without a change log, so history lived only in commit messages and had to be read back through `git log`.
- **Bilingual file naming aligned**: `README.md` is the Chinese original, `README.en.md` the English version; the switcher line on the first line is `中文 · [English](README.en.md)`.

### Unreleased (2026-11-24 — English alignment)

- English text aligned with the Chinese rewrite: three `rather than` constructions and the parallel headings removed.
- Cover placeholder comments added to both READMEs; cover description synced.

### Unreleased (2026-11-24 — README first screen rewritten)

- The README first screen now addresses an outside reader: one script, two finished forms, and what you install; the etymology, pronunciation and unverified-claim notes folded into one opening passage.
- Machine locations and "not A but B" parallelisms removed.

### Unreleased (2026-11-24 — outward copy neutralised)

- 44 references to sibling private skills and 19 channel- or profession-specific terms rewritten.
- MIT LICENSE added, with a note mapping it to the repository.

## 1.2.64 — 2026-11-24

Synced with the master copy at 1.2.64:

- C-exit images are cropped to rounded corners by `--radius`.
- Style slices and inspiration for the nine tile-work families added.
- Exit renaming: web file / editable file / image file.
- Place-name wording unified; cover added to the repository.

## 0.1.0 — 2026-11-24

First landing as a standalone repository: 17 beam families / 9 tile-work families / 5 full decks, all three exits (A/B/C) run offline.
