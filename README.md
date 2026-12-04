# Challenge 43 — Holiday P&L & Discount Effectiveness Dashboard

Power BI Project (PBIP) entry for **FP20 Analytics & ZoomCharts Challenge 43**, styled with the **Slate-Coral Editorial Boardroom Analytics** design system (V12 Modern UX dark-rail edition).

## Overview

- **Scope:** Three October–January holiday seasons (`2023/24`, `2024/25`, `2025/26`) across 8 European city markets (`7,735` sales lines / `5,406` orders), comparing Actual (`AC`) vs. Prior Year (`PY`) on contribution profit, margin, discounting, and returns.
- **Architecture:** 1920×1080 canvas with a dark `#2D3142` navigation sidebar (216 px), a `#F5F6F8` workspace holding a floating header card and white `#FFFFFF` zero-shadow analysis cards, a `#F2F3F5` outer mat, and two-hue semantic discipline:
  - **Blue Slate (`#4F5D75`)**: AC bars, favorable variances, positive bridge lifts, primary actions.
  - **Silver-Grey (`#8B909E` / `#B5BECC`)**: PY reference lines, PY bars, historical context.
  - **Coral Glow (`#EF8354`) / Burnt Coral (`#BA4B1D`)**: Margin erosion, adverse variances, and `15%+` return alerts.

## Report Structure

- **`1 · What happened & why` (`p1_what_why`)**: Thesis headline, dark-rail `Season` & `Channel` chips, a 5-tile native `cardVisual` KPI strip with PY delta/baseline reference labels and built-in Oct–Jan trends, horizontal P&L Contribution Bridge, Monthly Contribution area chart, a **ZoomCharts Discount Depth Combo** paired with a margin-%-by-band companion strip, and an expandable Campaign Scorecard matrix.
- **`2 · Where it leaks` (`p2_leaks`)**: 5 leak KPIs, Category × Campaign Type Returns Heatmap, and **4 ZoomCharts visuals** (Products 3-level Combo Bar, Segments › Channels Donut, Markets Scatter, Channel › Category Combo Bar).
- **`3 · What to do` (`p3_actions`)**: Dashed four-scenario upside callout (range, not a combined total — the four moves share sales lines), Upside by Move bar chart, analytical guardrails, and `ACT-01`–`ACT-04` recommendation rails whose evidence links name the visual they open and pre-select the recommended channel or category.
- **`Campaign profile` (`p4_campaign_profile`, drill-through)**: Campaign Event Facts, 4-column P&L bar table, Daily Net Sales columns, and a **ZoomCharts Discount Depth Combo** with the same margin-%-by-band companion strip.
- **`Snapshot tooltip` (`tt_snapshot`)** + slide-over **`Filters` / `Guide` / `Notes`** drawers via 23 PBIR bookmarks (drawer open/close and filter reset on each page, plus three pre-filtered evidence links).

## Repository Contents

- `Challenge43_SalesProfitability.pbip` — Power BI Project entry point
- `Challenge43_SalesProfitability.Report/` — PBIR page, visual, bookmark, theme, and 2× retina background definitions
- `Challenge43_SalesProfitability.SemanticModel/` — TMDL semantic model, calculation groups, and DAX measures
- `_build/src_v12/` — Python PBIR generator (`build_v12.py`), Playwright Chromium SVG-to-PNG background rasterizer (`bg12.py`), theme/report finalizer (`finalize12.py`), and the semantic-model patcher (`patch_model_v12.py`)
- `_build/merge_zc_license.py` — Helper script to merge a local ZoomCharts license into `HolidayPnL_C43_Theme.json`

## ZoomCharts License Note

The public repository intentionally excludes ZoomCharts trial/paid license keys from `Challenge43_SalesProfitability.Report/StaticResources/RegisteredResources/HolidayPnL_C43_Theme.json`. To apply your own license locally before opening in Power BI Desktop or exporting `.pbix`, place your license block in `_build/private/zc_license_theme.json` and run:

```powershell
python _build\merge_zc_license.py
```

## Rebuilding

Power BI Desktop must be closed. From the repository root:

```powershell
python _build/src_v12/patch_model_v12.py Challenge43_SalesProfitability.SemanticModel/definition/tables/_Measures.tmdl
python _build/src_v12/bg12.py
python _build/src_v12/build_v12.py Challenge43_SalesProfitability.Report
python _build/src_v12/finalize12.py Challenge43_SalesProfitability.Report _build/src_v12/design12
python _build/merge_zc_license.py
```

`patch_model_v12.py` and `finalize12.py` are idempotent; `build_v12.py` rewrites every page and
bookmark, so edit the generator rather than the PBIR JSON. Opening and saving the project in
Power BI Desktop normalizes the generated JSON (schema version bumps, ZoomCharts `license` /
`trialLicense` blocks, expanded series defaults); those diffs are expected and are not hand edits.
