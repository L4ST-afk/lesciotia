# Lesciotia · Change Log

`[中文](CHANGELOG.md) · English`

This file starts on 2026-11-24. The five earlier commits are backfilled from their commit messages.

## Unreleased (2026-12-01 — eleventh theme, "Yinxiang Cheng")

- **Added `assets/themes/yinxiang-cheng.css` (音像城 · Audio & Video Ctr, "Screen Hall")**: the CRT-on look of the Tianmingdu Aurora web GUI turned into a layout theme — phosphor type, 1px/3px scanlines (α≤.05), caustic water-light along the lower edge, 1px prism edges. No tubes, speakers or remotes are drawn; no rainbow fills or rainbow type.
- **Fonts internalised**: display `ShanWeiZhouHei 16` (6,751 glyphs / 358 KB) and body `RenOuFangSong 16` (7,543 glyphs / 605 KB), both SIL OFL 1.1 with `OFL.txt` shipped, registered in `assets/fonts/FONTS.md`, and `measure-metrics.py` re-run (fonts=14). Family names use the Latin name-table strings only — Chinese aliases in the fallback chain would silently drop `local()` and fail gates F4/F7.
- **Palette closed to two brand hues**: `--accent #57C8FF` (L*76.4) and `--accent-2 #A678F0` (L*59.7), ΔL*16.7; amber `#FFB257` and head-red `#FF6F91` moved to `--warn` / `--bad`. The first draft put cyan and amber on the same L* (ΔL*1.9) and was rejected by the greyscale check.
- **Pipeline wiring**: `gen-theme-preview.py` gained `YINXIANG_OVERRIDE` plus its branch; `check-preview-sync.py` registers the palette, guide lexicon (screen / water light) and nine `.yx-*` material owners; `export-theme-textures.py` gained `THEME_MATERIAL_WORDS` for per-theme vocabulary (phenomenon materials stay out of the global list) and exports 10 tiles; preview page and slice `docs/themes/yinxiang-cheng.png` generated.
- **Counts 10→11** across `SKILL.md`, `README.md`, `ATTRIBUTION.md`, `references/path-b-html.md`, `references/styles-unified.md`, `assets/themes/README.md` and the cover pill; `check_doc_claims.py` passes all 540 checks.
- **Two follow-ups (same pass)**: the caustic swatch got a circle-fitted variant `.yx-caustic-disc` (an 76px disc cannot hold the full-width caustics; ring pitch tightened to 5/6/13px with a brighter core), while `.yx-caustic` stays the full-page original and the material-owner table follows; the nav's current item became an amber outline plus a solid dot (the solid fill is reserved for the primary button; the dot lives on `::before` because `::after` is this theme's 1px prism ring, and `inset:0` would stretch it into an edge); and the name gained its subtitle, written out as 「音像城 ｜ 荧屏厅印象（Audio & Video Ctr · Screen Hall）」, matching the Wanhang Ferry phrasing.
- **Primary/secondary swapped (2026-12-01, per request)**: tungsten amber is now `--accent #E08A34` and phosphor cyan became `--accent-2 #57C8FF`, with prism violet taking `--warn`. The filament amber `#FFB257` is deliberately not used as primary — it sits on the same L* as the cyan (ΔL* 1.9, an automatic greyscale failure); the deeper tungsten `#E08A34` (L*65.2) is ΔL* 11.2 away. Follow-through: primary button and bar gels go tungsten, category tags move to the secondary cyan, `--accent-ink` becomes `#1B1206` (6.9:1 on amber), `--grad`/`--divider-accent` re-ordered, palette copy, MINI_SPEC and the `CATEGORY / PHOSPHOR` and `SELECTED / TUNGSTEN` caps updated.
- **Primary button rim (2026-12-01, reported)**: the solid amber button carried the multicolour prism ring (its conic gradient includes cyan and violet), so the rim read as a different palette. Fixed by narrowing `--accent`'s ring to a same-hue spectrum (amber → cream → tan); the spec-card primary is a `.pill`, not `.pill-accent`, so its cyan border and ring were warmed up too. From here the prism ring belongs to glass and ghost pieces only.
- **Pitfalls**: the preview override's `.board>*{position:relative}` overrode the template's absolute `.guide-panel` (same specificity, later in cascade) and dropped the panel into flow — `position` must be restated in the override. Dark material discs were lifted (scan, vignette, sea, carbon) and `.mats` widened to 9 columns, since the template ships 8 and the ninth wrapped.

## Unreleased (2026-11-29 — page contract and layout/change routing)

- **Added `scripts/check-page-contract.py` and `references/page-contract.md`**: one `pages/` source is checked separately for A/B/C: NN/slug continuity, parseable fields, A visuals, B families/styles, C page types and per-style fallbacks, and local refs. Reports carry a source SHA-256 and per-page C routes. Read-only; no second spec, and no substitute for prose, rendering or geometry gates.
- **Look up before adding a layout**: families registry → real family sections and parameters → coverage gate → existing style / parameter / new style. Missing assets, image-backend failure, C fallback and overflow take separate routes rather than a generic error page.
- **Verify by blast radius**: single-page edits, page insertion/removal/moves, whole-deck theme changes, argument changes and tool failures each have a minimum regression scope. Rework uses stable keys; repeatable failures become structural checks and negative fixtures, not a second layout-pitfall source.
- **Regression**: 14 positive/negative cases in `tests/test_page_contract.py`; script inventory 42→43 and References 63→64.

## Unreleased (2026-11-29 — naming sources tightened, English counts aligned)

- **`references/naming.md` sources rewritten**: the poem's title now follows the 2018 Liu Wenyuan critical edition (Zhonghua Book Company); the *Sibu Congkan* Ming reprint titles it *Zhi Wenzhou*, with a "Yangzi/Yangtse" variant — both readings kept side by side, none merged. "Rebuilt and inscribed in 1964" and "renovated in 2020" are downgraded to unverified; only the attested parts remain (the name comes from Wen Tianxiang's imagery, inscribed by Guo Moruo; the 2020 east-garden renewal only shows the pavilion sits inside the "Luofu snow shadow" landscape). SKILL.md and both READMEs follow the new wording.
- **English counts aligned**: `README.en.md` now reads 41 styles (three places), matching disk (17 families / 41 styles) and the Chinese edition.
- **`references/borrow/` leaves the public tree**: the adoption list names review channels, video IDs and usage scenes — internal working notes. Kept in the master, excluded from the mirror and from the rsync list. `.gitignore` regains `.DS_Store` and `.inksong-cmp/` (back-ports the 2026-11-28 mirror fix).
- **Wording cleanup only**: review-channel and internal-project names in SELFTEST.md, `references/geometry-exits.md` and `references/pptx-hygiene.md` are now neutral; no criterion wording was touched.

## Unreleased (2026-11-27 — disk reclaim: read-only cache inventory + baseline gate repair)

- **New `scripts/cache-report.py`**: zero-dependency, read-only inventory reporting kind / path / size / rebuild evidence / reclaim risk, all computed live from disk (⛔ deletes nothing, keeps no second count as truth). Ignore coverage uses `git check-ignore` when git is present, silently falls back to .gitignore text matching otherwise with one diagnostic line; `--repo` prints the repo-wide pycache view (sorted per skill, broken down by cpython tag). Reclaim commands are printed as suggestions only — executed by a human, never by the script.
- **Inventory findings**: `.venv` (~52M) has a rebuild source in SELFTEST.md §0's pip list, and SELFTEST explicitly requires the venv outside the skill dir — the in-dir copy is legacy, reclaim suggested pending human confirmation. `.inksong-cmp` (~17M) has no generating script referencing it, so regenerability is unproven: size noted, not reclaimed. ⛔ assets/examples untouched.
- **Script inventory catch-up**: `references/scripts-inventory.md` adds 7 scripts previously mentioned only in prose (measure-metrics / metrics / page_types / layout-corpus-extract / check-recipe-coverage / delivery_tier / make-guanghan-tiles) plus cache-report; header count aligned with disk (42). SKILL.md synced.
- **References 62→63**: `references/layout-corpus.md` registered.
- **Borrow-list v3 false-dangling fix**: 19 planned-but-unbuilt landing paths rewritten as "bare filename + (planned)" with a legend (full path = built and checkable); ⛔ the `check_doc_claims.py` criteria themselves unchanged. Doc gate now 512/512 green (25 red at dispatch baseline).
- **Evidence**: `internal-reviews/20261127-disk-reclaim-三席调研与落地.md` (all three seats verified independently: sailor / captain / mate). Per task card `skills-disk-reclaim-p1`; changes stay in the working tree for human sign-off, ⛔ no auto-commit.

## Unreleased (2026-11-27 — delivery-tier routing: no toolchain, plain-text tier)

> Basis: voyage card github-mirror-skills-refit-p1 — structural-analogy survey and graceful-degradation refit (2026-11-27).

- **Gap**: deck verification had two tiers — `check-fit.py` uses headless Chrome to measure whether type falls off the canvas, and `export-pptx.py` uses python-pptx to produce an editable file; meanwhile `check-deck-sync.py` / `check_doc_claims.py` / `build-deck.py` are pure standard library. There was no router between them: without python-pptx, `selftest.py` stalls in the morph fixture section, and the plain-text tier was never picked up automatically.
- **New `scripts/delivery_tier.py`**: probes Chrome (`CHROME_BIN` → platform defaults → PATH) and whether `python-pptx` imports. Both present → render tier; either missing → plain-text tier, with one line saying "enhancement not enabled: missing X" and the three `RENDER_ONLY` items listed under `lost`.
- **Pillow reported separately**: the render tier needs Chrome plus python-pptx, while Pillow is optional within optional — without it a deck still ships, only the line breaks are not locked. Folding it into the main criterion would turn "can ship" into "cannot ship".
- **One set of truth**: both tiers emit only gate name, exit code and last summary line; the plain-text tier never produces an out-of-canvas pixel count or a break position.
- **Three outcomes reported apart**: `pass` / `findings` / `incomplete` — "could not run" never impersonates "found something".
- **What is lost**: fit F1–F4 (type past the canvas edge or clipped by a rounded corner), editable PPTX and morph same-name objects, and locked line breaks.
- **Untouched**: the semantics of the existing gates, the artifacts under `examples/`, and the 25 prose-reconciliation findings from `check_doc_claims.py` (separate case).

## Unreleased (2026-11-25 — editable-file structural check)

- **Added `references/pptx-hygiene.md`**: eight structural-residue checks for native PPTX on the C exit (H1 shape effects / H2 text effects / H3 out-of-bounds and zero size / H4 empty text boxes / H5 font-size scatter / H6 font whitelist / H7 paragraph residue / H8 bold-italic), counter-example first, each with "how a misread goes wrong / how to check / what to do when it fails". The ideas were taken from the shape-and-text tidying routines inside the decompiled OKPlus 15, but every criterion and every line of wording is rewritten in this library's own terms rather than copying its form logic.
- **Added `scripts/check-pptx-hygiene.py`**: read-only, three exit states (0 no FAIL / 1 has FAIL / 2 missing dependency, unreadable file, or a full-page-bitmap deck judged not applicable); `--fix -o` removes only `effectLst` and zeroes paragraph spacing and indents, leaving geometry, sizes and fonts untouched; `--strict` counts WARN as failure. Measured on `examples/pptx/wash-sample.pptx` (4 pages, 960×540pt): originally FAIL 0 · WARN 10, `--fix` removed 4 `effectLst`, `--strict` exits 1, missing file exits 2.
- **Wired into the gates**: script inventory 30→31, references 60→61, a check command added to the C section of `qa-checklist.md`, and both counts in `SKILL.md` kept in step.

## Unreleased (2026-11-24 — repository skeleton alignment)

- **Added `AGENTS.md`**: commit identity, branches and worktrees, public-file boundaries, keeping both languages in step, and the pre-push check — the same skeleton as the other repositories in this series.
- **Added this file**: this was the only mature repository in the series without a change log, so history lived only in commit messages and had to be read back through `git log`.
- **Bilingual file naming aligned**: `README.md` is the Chinese original, `README.en.md` the English version; the switcher line on the first line is `中文 · [English](README.en.md)`.

## 1.2.64 — 2026-11-24

Synced with the master copy at 1.2.64:

- C-exit images are cropped to rounded corners by `--radius`.
- Style slices and inspiration for the nine tile-work families added.
- Exit renaming: web file / editable file / image file.
- Place-name wording unified; cover added to the repository.

## Unreleased (2026-11-24 — English alignment)

- English text aligned with the Chinese rewrite: three `rather than` constructions and the parallel headings removed.
- Cover placeholder comments added to both READMEs; cover description synced.

## Unreleased (2026-11-24 — README first screen rewritten)

- The README first screen now addresses an outside reader: one script, two finished forms, and what you install; the etymology, pronunciation and unverified-claim notes folded into one opening passage.
- Machine locations and "not A but B" parallelisms removed.

## Unreleased (2026-11-24 — outward copy neutralised)

- 44 references to sibling private skills and 19 channel- or profession-specific terms rewritten.
- MIT LICENSE added, with a note mapping it to the repository.

## 0.1.0 — 2026-11-24

First landing as a standalone repository: 17 beam families / 9 tile-work families / 5 full decks, all three exits (A/B/C) run offline.
