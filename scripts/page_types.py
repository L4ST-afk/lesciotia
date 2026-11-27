#!/usr/bin/env python3
"""C 出口页型清单（唯一正本）。

为什么单开一件：`_families.json` 的 `c_fallback` 要判「目标页型在不在 C 的名单里」，
而名单原先只活在 `export-pptx.py` 的 `PAGES` 字典里 —— 检查闸要读它就得 import 整个
导出器（连带 python-pptx），闸会因为「装不上 pptx」而红，红的原因跟被查的事无关。

所以名单搬到这，导出器与梁架闸共读：
  - `export-pptx.py` 启动时断言 `tuple(PAGES) == PAGE_TYPES`，漂移即报错（⛔ 不许各写一份）；
  - `check-layouts.py` 只 import 本件（无第三方依赖），用来判 `c_fallback.to` 是否越界。

⛔ 加页型＝改这里 + 在 `PAGES` 里加方法名映射 + 补渲染函数，三处一起改；只改一处会被上面的断言拦下。
"""

PAGE_TYPES = (
    'cover', 'bullets', 'kpi', 'end',
    'comparison', 'timeline', 'table', 'quote',
    'figure', 'figures', 'code', 'chart', 'wash',
)
