"""Did the inflation swap market predict euro inflation well? (Bloomberg EUSWI5 / EUSWI10, monthly 2004-2026)

Every month-end t I "buy inflation": I receive HICP(m-3+12T)/HICP(m-3) - 1 and pay (1 + K)^T - 1,
with K the swap rate on that day. The P&L at maturity, per 100 of notional, tells who was right.
"""
import pandas as pd


def swap_vs_realised(swaps, hicp, years):
    """One row per start month with the swap rate, the realised inflation and the P&L of the inflation buyer."""
    rows = []
    last = hicp.index[-1]
    for _, r in swaps.iterrows():
        start = pd.Period(r["date"], "M") - 3
        end = start + 12 * years
        if end > last:
            break
        realised = (hicp[end] / hicp[start]) ** (1 / years) - 1
        k = r["last"] / 100
        pnl = 100 * (hicp[end] / hicp[start] - (1 + k) ** years)
        rows.append({"date": r["date"], "swap_%": 100 * k, "realised_%": 100 * realised,
                     "error_%": 100 * (realised - k), "pnl_buyer": pnl})
    return pd.DataFrame(rows)


def summary(table, years):
    return {"tenor": f"{years}y",
            "trades": len(table),
            "first start": table["date"].iloc[0],
            "last start": table["date"].iloc[-1],
            "avg swap rate %": round(table["swap_%"].mean(), 2),
            "avg realised %": round(table["realised_%"].mean(), 2),
            "avg error (realised - swap) %": round(table["error_%"].mean(), 2),
            "buyer wins %": round(100 * (table["pnl_buyer"] > 0).mean(), 1),
            "avg P&L buyer (per 100)": round(table["pnl_buyer"].mean(), 2)}
