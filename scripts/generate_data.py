"""
Generates the fictional dataset behind the dashboard (reproducible: fixed random seed).

Company: Halden Freight Ltd, a fictional UK same-day courier, parcels and contract logistics SME.
Scenarios: Actual (Jan-Nov 2026), Budget (FY2026), Forecast (11+1: Jan-Nov actuals + Dec reforecast),
Prior Year (FY2025 actuals). Built-in story, so the variances have something to explain:
  * Fuel price spike Jul-Sep (+22%), easing to +12% in Oct-Dec
  * New contract logistics customer in London from June (+£25k revenue a month)
  * Midlands lost a same-day customer in April (-12% same-day revenue from then on)
  * Marketing underspent in H1 (campaign delayed), catches up in Q4

Run:  python scripts/generate_data.py      (writes data/*.csv)
"""
import csv
import os
import random

random.seed(7)
OUT = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(OUT, exist_ok=True)

MONTHS = list(range(1, 13))
SEASON = {1: 0.90, 2: 0.93, 3: 1.00, 4: 0.98, 5: 1.00, 6: 1.00, 7: 0.98, 8: 0.94, 9: 1.02, 10: 1.05, 11: 1.22, 12: 1.30}
REGIONS = ["London", "South East", "Midlands", "Central"]
SCALE = {"London": 1.0, "South East": 0.6, "Midlands": 0.45}

accounts = [
    # id, name, group, subgroup, sign (+1 revenue, -1 cost), sort
    ("4000", "Same-day courier", "Revenue", "Revenue", 1, 10),
    ("4100", "Next-day parcels", "Revenue", "Revenue", 1, 20),
    ("4200", "Contract logistics", "Revenue", "Revenue", 1, 30),
    ("5000", "Driver costs", "Cost of sales", "Direct costs", -1, 40),
    ("5100", "Fuel", "Cost of sales", "Direct costs", -1, 50),
    ("5200", "Vehicle leasing & maintenance", "Cost of sales", "Direct costs", -1, 60),
    ("5300", "Subcontractors", "Cost of sales", "Direct costs", -1, 70),
    ("6000", "Staff costs", "Operating expenses", "Overheads", -1, 80),
    ("6100", "Premises", "Operating expenses", "Overheads", -1, 90),
    ("6200", "Technology", "Operating expenses", "Overheads", -1, 100),
    ("6300", "Marketing", "Operating expenses", "Overheads", -1, 110),
    ("6400", "General & admin", "Operating expenses", "Overheads", -1, 120),
]


def noise(sd=0.025):
    return 1 + random.gauss(0, sd)


def base_revenue(region, acc, m, growth=1.0):
    if region == "Central":
        return 0.0
    b = {"4000": 95000, "4100": 70000, "4200": 40000}[acc] * SCALE[region]
    return b * SEASON[m] * growth


def build(scenario, year):
    """Returns dict[(month, region, account)] = positive amount, plus KPIs."""
    v, k = {}, {}
    growth = 1.12 if year == 2026 else 1.0
    for m in MONTHS:
        for r in REGIONS:
            rev = {}
            for a in ("4000", "4100", "4200"):
                x = base_revenue(r, a, m, growth)
                if scenario in ("Actual", "Forecast") and year == 2026:
                    if r == "London" and a == "4200" and m >= 6:
                        x += 25000                       # new contract win
                    if r == "Midlands" and a == "4000" and m >= 4:
                        x *= 0.88                        # lost customer
                    if scenario == "Actual" or m <= 11:
                        x *= noise()
                elif scenario == "Prior Year":
                    x *= noise(0.03)
                rev[a] = round(x, 0)
                v[(m, r, a)] = rev[a]
            total = sum(rev.values())
            fuel_mult = 1.0
            if scenario in ("Actual", "Forecast") and year == 2026:
                fuel_mult = 1.22 if m in (7, 8, 9) else (1.12 if m >= 10 else 1.0)
            if r != "Central":
                v[(m, r, "5000")] = round((rev["4000"] * 0.38 + rev["4100"] * 0.30 + rev["4200"] * 0.18) * (noise(0.015) if scenario != "Budget" else 1), 0)
                v[(m, r, "5100")] = round(total * 0.085 * fuel_mult * (noise(0.02) if scenario != "Budget" else 1), 0)
                v[(m, r, "5200")] = round(14000 * SCALE[r] * (1.04 if year == 2026 else 1) * (noise(0.01) if scenario != "Budget" else 1), 0)
                peak = 1.35 if m in (11, 12) else 1.0
                v[(m, r, "5300")] = round(rev["4200"] * 0.12 * peak * (noise(0.04) if scenario != "Budget" else 1), 0)
                v[(m, r, "6000")] = round(22000 * SCALE[r] * (1.05 if year == 2026 else 1) * (noise(0.01) if scenario != "Budget" else 1), 0)
                v[(m, r, "6100")] = round(9000 * SCALE[r], 0)
                for a in ("6200", "6300", "6400"):
                    v[(m, r, a)] = 0.0
                # ops KPIs
                same_day = rev["4000"] / 18.0
                next_day = rev["4100"] / 7.5
                k[(m, r)] = dict(deliveries=round(same_day + next_day),
                                 on_time_pct=round(min(0.995, (0.972 if scenario == "Budget" else 0.968) + random.gauss(0, 0.006) - (0.012 if m in (11, 12) and scenario != "Budget" else 0)), 4),
                                 drivers=round((same_day + next_day) / 520))
            else:
                for a in ("5000", "5100", "5200", "5300"):
                    v[(m, r, a)] = 0.0
                v[(m, r, "6000")] = round(48000 * (1.05 if year == 2026 else 1) * (noise(0.01) if scenario != "Budget" else 1), 0)
                v[(m, r, "6100")] = round(11000, 0)
                v[(m, r, "6200")] = round(9500 * (1.1 if year == 2026 else 1) * (noise(0.03) if scenario != "Budget" else 1), 0)
                mk = 7000 * (1.2 if year == 2026 else 1)
                if scenario in ("Actual", "Forecast") and year == 2026:
                    mk *= 0.55 if m <= 6 else (1.45 if m >= 10 else 1.0)
                v[(m, r, "6300")] = round(mk * (noise(0.05) if scenario != "Budget" else 1), 0)
                v[(m, r, "6400")] = round(6500 * (noise(0.03) if scenario != "Budget" else 1), 0)
    return v, k


actual, k_act = build("Actual", 2026)
budget, k_bud = build("Budget", 2026)
py, k_py = build("Prior Year", 2025)
# Forecast (11+1): Jan-Nov = actuals, Dec = reforecast using the known trends
fc_dec, k_fc = build("Forecast", 2026)
forecast = {key: (actual[key] if key[0] <= 11 else fc_dec[key]) for key in actual}
kpi_fc = {key: (k_act[key] if key[0] <= 11 else k_fc[key]) for key in k_act}

LAST_ACTUAL = 11
rows = []
for scen, data, year in (("Actual", actual, 2026), ("Budget", budget, 2026), ("Forecast", forecast, 2026), ("Prior Year", py, 2026)):
    for (m, r, a), amt in sorted(data.items()):
        if scen == "Actual" and m > LAST_ACTUAL:
            continue
        if amt == 0:
            continue
        rows.append(dict(date=f"2026-{m:02d}-01", region=r, account_id=a, scenario=scen, amount=amt))
# Prior year rows are stamped with the matching 2026 month so PY sits alongside CY in the model

with open(os.path.join(OUT, "fact_financials.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["date", "region", "account_id", "scenario", "amount"], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)

krows = []
for scen, data in (("Actual", k_act), ("Budget", k_bud), ("Forecast", kpi_fc), ("Prior Year", k_py)):
    for (m, r), d in sorted(data.items()):
        if scen == "Actual" and m > LAST_ACTUAL:
            continue
        krows.append(dict(date=f"2026-{m:02d}-01", region=r, scenario=scen, **d))
with open(os.path.join(OUT, "fact_operations.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["date", "region", "scenario", "deliveries", "on_time_pct", "drivers"], lineterminator="\n")
    w.writeheader()
    w.writerows(krows)

with open(os.path.join(OUT, "dim_account.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["account_id", "account_name", "account_group", "subgroup", "sign", "sort_order"])
    w.writerows(accounts)

with open(os.path.join(OUT, "dim_region.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["region", "region_type", "sort_order"])
    for i, r in enumerate(REGIONS):
        w.writerow([r, "Overheads" if r == "Central" else "Trading", i + 1])

with open(os.path.join(OUT, "dim_date.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["date", "year", "month_no", "month", "quarter", "fiscal_period", "is_actual"])
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    for m in MONTHS:
        w.writerow([f"2026-{m:02d}-01", 2026, m, names[m - 1], f"Q{(m - 1) // 3 + 1}", f"P{m:02d}", int(m <= LAST_ACTUAL)])

print(f"fact_financials: {len(rows)} rows, fact_operations: {len(krows)} rows")
