"""Run the whole project: inflation curve, OAT€i, the 0% floor note, scenarios and the swap backtest.

python download_data.py   (once, ECB data)
python run_analysis.py    (prints the results and saves tables and charts in results/)
"""
import numpy as np
import pandas as pd

import backtest
import bonds
import inflation as inf
import note
import plots

pd.set_option("display.width", 140)
OUT = "results/"

ISSUER_SPREAD = 1.00   # % over the AAA curve: funding cost of the issuing bank (assumption)
MARGIN = 2.0           # % of notional kept by the bank at issue (assumption)


def title(text):
    print("\n" + "=" * len(text) + "\n" + text + "\n" + "=" * len(text))


# ---------------------------------------------------------------- data
hicp = inf.load_hicp()
aaa = pd.read_csv("data/ecb_aaa_curve.csv")
swaps = pd.read_csv("data/bloomberg/euswi_curve_2026-11-23.csv")
linkers = pd.read_csv("data/bloomberg/oatei_2026-11-23.csv")
oats = pd.read_csv("data/bloomberg/oat_nominal_2026-11-23.csv")
swap_rates = dict(zip(swaps["tenor"], swaps["last"]))

# ---------------------------------------------------------------- 1. inflation curve
title("1. Euro inflation curve from zero-coupon swaps (Bloomberg, 23/11/2026)")
season = inf.seasonality(hicp)
curve = inf.build_curve(hicp, swap_rates, season)
print(f"Last published HICP ex tobacco: {hicp.index[-1]} = {hicp.iloc[-1]}  (base month of today's swaps: "
      f"{inf.BASE_MONTH} = {hicp[inf.BASE_MONTH]})")
print("Seasonality (average effect on the monthly change, %):")
print((100 * season).round(2).to_string())

pillars = pd.DataFrame({"tenor": list(swap_rates.keys()), "swap_%": list(swap_rates.values())})
pillars["expected_HICP"] = [curve[inf.BASE_MONTH + 12 * t] for t in pillars["tenor"]]
fwd = inf.forward_yoy(curve, range(1, 31))
pillars["fwd_yoy_in_that_year_%"] = [100 * fwd[t] for t in pillars["tenor"]]
print(pillars.round(3).to_string(index=False))
curve.loc[:"2056-12"].to_frame("hicp_expected").to_csv(OUT + "inflation_curve.csv")

# ---------------------------------------------------------------- 2. OAT€i
title("2. OAT€i: yields, breakevens and pricing with the swap curve")
spreads = bonds.fit_french_spreads(oats, aaa)
zero_fr = bonds.french_curve(aaa, spreads)
print("Nominal OATs: my yield vs Bloomberg, z-spread over the ECB AAA curve")
for (_, b), z in zip(oats.iterrows(), spreads["z_spread"]):
    y = bonds.yield_from_price(b["coupon"], b["maturity"], b["clean_price"])
    print(f"  {b['name']:<16} price {b['clean_price']:>8.3f}  yield {y:.4f}% (BBG {b['yield']:.4f}%)  "
          f"spread over AAA {100 * z:.0f} bp")

oat_years = [bonds.year_frac(inf.VALUATION, m) for m in oats["maturity"]]
rows = []
for _, b in linkers.iterrows():
    t = bonds.year_frac(inf.VALUATION, b["maturity"])
    real = bonds.yield_from_price(b["coupon"], b["maturity"], b["clean_price"])
    nominal = np.interp(t, oat_years, oats["yield"])
    bond_be = 100 * ((1 + nominal / 100) / (1 + real / 100) - 1)
    swap_be = np.interp(t, swaps["tenor"], swaps["last"])
    dirty = b["clean_price"] + bonds.accrued(b["coupon"], b["maturity"])
    model = bonds.linker_model_price(b, curve, zero_fr)
    ir_check = bonds.linker_index_ratio(curve, b["base_date"], inf.VALUATION)
    rows.append({"bond": b["name"], "years": round(t, 1),
                 "real_yield_%": round(real, 3), "nominal_OAT_yield_%": round(nominal, 3),
                 "bond_breakeven_%": round(bond_be, 3), "swap_rate_%": round(swap_be, 3),
                 "swap_minus_bond_bp": round(100 * (swap_be - bond_be), 0),
                 "market_dirty": round(dirty, 3), "swap_model_dirty": round(model, 3),
                 "model_minus_market": round(model - dirty, 3),
                 "index_ratio_BBG": b["index_ratio"], "index_ratio_ECB_data": round(ir_check, 5)})
linker_table = pd.DataFrame(rows)
print(linker_table.drop(columns=["index_ratio_BBG", "index_ratio_ECB_data"]).to_string(index=False))
print("\nIndex ratio check (Bloomberg vs my calculation with ECB HICP data):")
print(linker_table[["bond", "index_ratio_BBG", "index_ratio_ECB_data"]].to_string(index=False))
linker_table.to_csv(OUT + "oatei_today.csv", index=False)

# ---------------------------------------------------------------- 3. the note
title("3. 10-year note: max(HICP YoY, 0%) + fixed coupon, 100% capital")
sigma = note.yoy_vol(hicp)
print(f"Normal vol of YoY inflation (standard deviation of HICP YoY 2004-2026): {100 * sigma:.2f}%")
issuer = lambda t: np.exp(-(bonds.aaa_rate(aaa, t) + ISSUER_SPREAD) / 100 * t)
table, blocks = note.price_note(fwd, issuer, sigma)
add_on = note.fixed_add_on(blocks, margin=MARGIN)
print(table.round(3).to_string())
print(f"\nIssuer curve: AAA + {ISSUER_SPREAD:.2f}%  (10y zero rate {bonds.aaa_rate(aaa, 10) + ISSUER_SPREAD:.2f}%)")
print(f"  zero-coupon bond      {blocks['zero_coupon']:6.2f}")
print(f"  10 YoY inflation swaps{blocks['yoy_swaps']:7.2f}")
print(f"  10 floors at 0%       {blocks['floors']:6.2f}   (= {100 * blocks['floors'] / blocks['annuity']:.0f} bp of coupon per year)")
print(f"  bank margin           {MARGIN:6.2f}")
print(f"  left for the fixed coupon: {100 - MARGIN - blocks['zero_coupon'] - blocks['yoy_swaps'] - blocks['floors']:.2f}"
      f"  / annuity {blocks['annuity']:.3f}  =>  fixed add-on {add_on:.2f}% per year")
print(f"\nTerm sheet: coupon = max(HICP YoY, 0%) + {add_on:.2f}% every year for 10 years, 100% capital at maturity")
table.to_csv(OUT + "note_pricing.csv")

# sensitivities
sens = []
for vol in [0.0, 1.0, round(100 * sigma, 2), 3.0]:
    for spread in [0.5, 1.0, 1.5]:
        disc = lambda t, s=spread: np.exp(-(bonds.aaa_rate(aaa, t) + s) / 100 * t)
        _, b2 = note.price_note(fwd, disc, vol / 100)
        sens.append({"vol %": vol, "issuer spread %": spread,
                     "floors": round(b2["floors"], 2), "fixed add-on %": round(note.fixed_add_on(b2, margin=MARGIN), 2)})
sens = pd.DataFrame(sens)
print("\nSensitivity of the fixed coupon to the vol and to the issuer's funding spread:")
print(sens.pivot(index="vol %", columns="issuer spread %", values="fixed add-on %").to_string())
sens.to_csv(OUT + "note_sensitivity.csv", index=False)

# ---------------------------------------------------------------- 4. scenarios and history
title("4. What the floor does: history and scenarios")
realised = inf.realised_yoy(hicp)
print("August-on-August HICP ex tobacco, years when the 0% floor would have paid:")
print((100 * realised[realised < 0]).round(2).to_string())

scen = {
    "Market forwards": [fwd[i] for i in note.YEARS],
    "Repeat 2013-2022": list(realised.loc["2013-08":"2022-08"].iloc[:10]),
    "Deflation 2028-2031 (-1%)": [fwd[1], fwd[2], -0.01, -0.01, -0.01, -0.01, fwd[7], fwd[8], fwd[9], fwd[10]],
    "Energy shock (repeat 2021-2026)": list(realised.loc["2021-08":"2026-08"]) + [fwd[i] for i in range(7, 11)],
}
rows = []
for name, path in scen.items():
    c = note.note_coupons(path, add_on)
    c0 = note.note_coupons(path, 0.0)
    rows.append({"scenario": name, "avg inflation %": round(100 * np.mean(path), 2),
                 "years floor used": int(np.sum(np.array(path) < 0)),
                 "avg coupon %": round(c.mean(), 2), "note yield %": round(note.irr(c), 2),
                 "real yield %": round(note.irr(c) - 100 * np.mean(path), 2),
                 "without floor, yield %": round(note.irr(np.array(path) * 100 + add_on), 2)})
scen_table = pd.DataFrame(rows)
print(scen_table.to_string(index=False))
scen_table.to_csv(OUT + "note_scenarios.csv", index=False)

# ---------------------------------------------------------------- 5. backtest swaps vs realised inflation
title("5. Inflation swaps vs realised inflation (Bloomberg monthly 2004-2026)")
results = {}
summaries = []
for years in [5, 10]:
    hist = pd.read_csv(f"data/bloomberg/euswi{years}_monthly_2004_2026.csv")
    t = backtest.swap_vs_realised(hist, hicp, years)
    results[years] = (hist, t)
    summaries.append(backtest.summary(t, years))
    t.to_csv(OUT + f"backtest_swap_{years}y.csv", index=False)
summ = pd.DataFrame(summaries).set_index("tenor").T
print(summ.to_string())
by_year = results[5][1].assign(year=lambda d: d["date"].str[:4]).groupby("year")[["swap_%", "realised_%", "pnl_buyer"]].mean()
print("\n5y swap: average by start year")
print(by_year.round(2).to_string())

# ---------------------------------------------------------------- charts
plots.all_charts(hicp, season, curve, swaps, fwd, linker_table, table, blocks, add_on, realised, results, OUT)
print("\nCharts saved in results/")
