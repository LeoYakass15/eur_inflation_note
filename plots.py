"""Charts of the project (saved as PNG in results/)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def all_charts(hicp, season, curve, swaps, fwd, linkers, note_table, blocks, add_on, realised, backtests, out):
    # 1. realised inflation and the 0% floor
    yoy = 100 * (hicp / hicp.shift(12) - 1).dropna()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(yoy.index.to_timestamp(), yoy.values, color="tab:blue", lw=1.2, label="HICP ex tobacco, YoY (monthly)")
    aug = 100 * realised
    colors = ["tab:red" if v < 0 else "tab:gray" for v in aug.values]
    ax.bar(aug.index.to_timestamp(), aug.values, width=200, color=colors, alpha=0.6, label="August-on-August (note fixing)")
    ax.axhline(0, color="black", lw=1)
    ax.set_title("Euro area inflation: the 0% floor pays in red years (2009, 2020)")
    ax.set_ylabel("%")
    ax.legend()
    save(fig, out + "01_hicp_history.png")

    # 2. seasonality
    fig, ax = plt.subplots(figsize=(8, 4))
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    ax.bar(months, 100 * season.values, color=["tab:red" if v < 0 else "tab:green" for v in season.values])
    ax.axhline(0, color="black", lw=0.8)
    ax.set_title("HICP seasonality (2014-2025): sales in January and July, spring increases")
    ax.set_ylabel("effect on the monthly change, %")
    save(fig, out + "02_seasonality.png")

    # 3. inflation curve
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    ax = axes[0]
    path = curve.loc["2020-01":"2036-12"]
    known = path.loc[:"2026-10"]
    ax.plot(known.index.to_timestamp(), known.values, color="black", label="published HICP")
    proj = path.loc["2026-10":]
    ax.plot(proj.index.to_timestamp(), proj.values, color="tab:blue", label="expected by the swap market")
    ax.set_title("HICP ex tobacco: published and expected (with seasonality)")
    ax.legend()
    ax = axes[1]
    ax.plot(swaps["tenor"], swaps["last"], "o-", label="zero-coupon swap rate (average inflation to T)")
    ax.step(fwd.index, 100 * fwd.values, where="pre", color="tab:orange", label="forward YoY inflation in year T")
    ax.axhline(2, color="gray", ls="--", lw=0.8, label="ECB target 2%")
    ax.set_xlabel("years")
    ax.set_ylabel("%")
    ax.set_title("Inflation swap curve, 23/11/2026")
    ax.legend()
    save(fig, out + "03_inflation_curve.png")

    # 4. OAT€i breakevens vs swaps
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(swaps["tenor"], swaps["last"], "o-", label="inflation swap (Bloomberg)")
    ax.plot(linkers["years"], linkers["bond_breakeven_%"], "s", ms=9, color="tab:red", label="OAT€i breakeven (nominal OAT - OAT€i)")
    for _, r in linkers.iterrows():
        ax.annotate(r["bond"].replace("OATei ", ""), (r["years"], r["bond_breakeven_%"]), textcoords="offset points", xytext=(5, -12), fontsize=8)
    ax.set_xlabel("years")
    ax.set_ylabel("%")
    ax.set_title("Bond breakevens vs inflation swaps")
    ax.legend()
    save(fig, out + "04_breakevens_vs_swaps.png")

    # 5. note building blocks
    fig, ax = plt.subplots(figsize=(8, 4.5))
    fixed = add_on * blocks["annuity"]
    margin = 100 - blocks["zero_coupon"] - blocks["yoy_swaps"] - blocks["floors"] - fixed
    parts = [("zero-coupon\nbond", blocks["zero_coupon"]), ("YoY inflation\nswaps", blocks["yoy_swaps"]),
             ("floors 0%", blocks["floors"]), (f"fixed coupon\n{add_on:.2f}%/yr", fixed), ("bank\nmargin", margin)]
    bottom = 0
    for i, (name, v) in enumerate(parts):
        ax.bar(i, v, bottom=bottom, color=f"C{i}")
        if v > 5:
            ax.text(i, bottom + v / 2, f"{v:.1f}", ha="center", va="center", color="white", fontweight="bold")
        else:
            ax.text(i, bottom + v + 1, f"{v:.1f}", ha="center", va="bottom", fontweight="bold")
        bottom += v
    ax.set_xticks(range(len(parts)))
    ax.set_xticklabels([p[0] for p in parts])
    ax.set_ylim(0, 105)
    ax.set_title("What the client's 100 EUR pays for")
    save(fig, out + "05_note_building_blocks.png")

    # 6. floors year by year
    fig, ax1 = plt.subplots(figsize=(8, 4.5))
    ax1.bar(note_table.index, note_table["pv_floor"], color="tab:purple", alpha=0.7, label="floor value (per 100)")
    ax1.set_xlabel("coupon year")
    ax1.set_ylabel("value per 100 notional")
    ax2 = ax1.twinx()
    ax2.plot(note_table.index, note_table["prob_floor_%"], "o-", color="tab:red", label="probability YoY < 0%")
    ax2.set_ylabel("%")
    ax1.set_title("The 0% floor: value and probability of use, by year")
    fig.legend(loc="upper left", bbox_to_anchor=(0.1, 0.9))
    save(fig, out + "06_floor_by_year.png")

    # 7. backtest
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for ax, years in zip(axes, [5, 10]):
        hist, t = backtests[years]
        ax.plot(np.array(hist["date"], dtype="datetime64[ns]"), hist["last"], color="tab:blue", label=f"EUSWI{years} on the start date")
        ax.plot(np.array(t["date"], dtype="datetime64[ns]"), t["realised_%"], color="tab:red", label=f"inflation realised over the next {years} years")
        ax.axhline(2, color="gray", ls="--", lw=0.8)
        ax.set_title(f"{years}y inflation swap vs what happened")
        ax.legend(fontsize=8)
    axes[0].set_ylabel("% per year")
    save(fig, out + "07_swap_vs_realised.png")
