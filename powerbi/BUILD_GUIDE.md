# Power BI build guide

Builds the `.pbix` version of the dashboard from this repo in about an hour, using Power BI Desktop (free, Windows).
Everything you need is in this folder: `power_query.m`, `measures.dax` and `theme.json`.

## 1. Load the data (10 min)

1. **Home > Transform data**, then **Manage parameters > New parameter**: name `DataFolder`, type Text, value = the full path to this repo's `data\` folder, **including the trailing backslash**.
2. For each block in `power_query.m`: **New Source > Blank query > Advanced editor**, paste the block, and rename the query to the name in its header (`dim_date`, `dim_account`, `dim_region`, `fact_financials`, `fact_operations`, `_Measures`).
3. **Close & Apply**.

## 2. Model the star schema (10 min)

In **Model view**, create these relationships (all many-to-one, single direction, from fact to dimension):

| From (many) | To (one) |
|---|---|
| `fact_financials[date]` | `dim_date[date]` |
| `fact_financials[account_id]` | `dim_account[account_id]` |
| `fact_financials[region]` | `dim_region[region]` |
| `fact_operations[date]` | `dim_date[date]` |
| `fact_operations[region]` | `dim_region[region]` |

Then:
- **Mark `dim_date` as the date table** (Table tools > Mark as date table > `date`). The YTD measures depend on this.
- **Sort by column:** `dim_date[month]` by `month_no`, `dim_account[account_name]` by `sort_order`, `dim_region[region]` by `sort_order`.
- Hide the fact table columns and `_Measures[x]` from report view, so report builders only use dimensions and measures.

```
             dim_date
                │
 dim_account ── fact_financials ── dim_region ── fact_operations ── dim_date
```

## 3. Add the measures (5 min)

Open **DAX query view**, paste all of `measures.dax`, click **Run**, then **Update model with changes**.
All 43 measures land in the `_Measures` table, and the `EVALUATE` at the bottom returns a one-row check.

**Reconciliation check (YTD Nov 2026, all regions).** Your numbers must match these before you build any visuals:

| Measure | Expected |
|---|---:|
| Revenue | £5,294,016 |
| Gross Margin % | 50.9% |
| EBITDA | £1,029,730 |
| EBITDA Budget | £986,502 |
| Var vs Budget (EBITDA) | +£43,228 |
| FY EBITDA Forecast | £1,196,407 |
| FY EBITDA Budget | £1,152,709 |
| Deliveries | 367,122 |
| On-time % | 96.6% |
| Revenue per Delivery | £11.24 |
| Fuel per Delivery | £1.04 |
| Revenue, London only | £2,687,710 |

The same figures appear in the web dashboard (`docs/index.html`) and are produced from the same CSVs, so all three versions agree.

## 4. Apply the theme

**View > Themes > Browse for themes >** `theme.json`. It sets the colours (validated for colour-blind separation), card styling, and blue/red waterfall colours for favourable and adverse variances.

## 5. Build the pages (30 min)

Put a slicer bar at the top of every page: `dim_region[region]` (buttons) and `dim_date[month]` (dropdown, single select, default Nov). Use **View > Sync slicers** so they apply to all pages.

### Page 1: Overview
| Visual | Fields |
|---|---|
| 5 cards (new card visual) | `Revenue`, `Gross Margin %`, `EBITDA`, `EBITDA Margin %`, `FY EBITDA Forecast`. Add `Var vs Budget` / `GM pp vs Budget` as the reference label, coloured with `Var Colour` |
| Line chart: monthly revenue | X `dim_date[month]` · Y `Actual`, `Budget`, `Prior Year`, filtered to `account_group = Revenue`. Turn off the month slicer interaction (Format > Edit interactions) so the full year always shows |
| Waterfall: EBITDA bridge | Category `dim_account[bridge_group]` · Y `Var vs Budget`. Sorted by category, totals on |
| Text: key message | Card showing the `Headline` measure |

### Page 2: P&L variance
Matrix: Rows `account_group` > `account_name` · Values `Actual (display)`, `Budget (display)`, `Var vs Budget`, `Var vs Budget %`, `YoY %`, `FY Forecast`, `FY Budget`.
Conditional formatting: font colour of the variance columns by field value = `Var Colour`. Add `Var Icon` as a narrow column for the ▲/▼ cue.

### Page 3: Regions
Clustered column: X `dim_region[region]` (filter out Central) · Y `Revenue`, `Revenue Budget`.
Matrix: Rows `region` · Values `Revenue`, `Var vs Budget`, `Gross Margin %`, `GM pp vs Budget`, `EBITDA`.

### Page 4: Unit economics
Cards: `Deliveries`, `Revenue per Delivery`, `Fuel per Delivery`, `On-time %`.
Line: X `month` · Y `Fuel per Delivery` (shows the Q3 fuel spike).
Line: X `month` · Y `On-time %` with a constant line at `On-time Target`.

## 6. Publish to the repo

1. Save as `powerbi/FPA_Performance_Dashboard.pbix`.
2. Screenshot each page (1600 px wide) into `images/powerbi_*.png`.
3. Optional: **Publish to web** (Power BI service) and add the public link to the README. Only do this with fictional data like this repo's, never with real company data.

## Design decisions worth explaining in an interview

- **One signed-amount measure.** Costs are stored positive and flipped once with `dim_account[sign]`, so "positive variance = favourable" holds on every line without per-line IF logic.
- **Like-for-like comparisons.** Budget and PY only count months that have actuals (`is_actual = 1`), so YTD in November never compares 11 months of actuals with 12 of budget.
- **11+1 forecast.** The forecast scenario holds actuals for Jan to Nov plus a reforecast for December, so the full-year view is always current.
- **Star schema, not one flat table.** Small dimensions plus narrow facts keep the model fast and make slicers behave predictably.
