"""Euro inflation curve: HICP history, seasonality and the curve implied by zero-coupon inflation swaps.

Conventions (EUR zero-coupon inflation swap on HICP ex tobacco):
- the swap traded in month m uses the index of month m-3 as base (3-month lag, no interpolation);
- at maturity T years it pays  HICP(m-3+12T) / HICP(m-3) - 1  against  (1 + K)^T - 1.
So the swap rate K_T tells me the market's expected index:  HICP(m-3+12T) = HICP(m-3) * (1 + K_T)^T.
"""
import numpy as np
import pandas as pd

VALUATION = pd.Timestamp("2026-11-25")   # settlement date of the Bloomberg prices (trade 23/11/2026)
BASE_MONTH = pd.Period("2026-08", "M")   # November 2026 minus 3 months


def load_hicp(path="data/hicp_xt.csv"):
    """Monthly HICP ex tobacco as a Series indexed by monthly Period."""
    df = pd.read_csv(path)
    return pd.Series(df["hicp_xt"].values, index=pd.PeriodIndex(df["month"], freq="M"), name="hicp")


def seasonality(hicp, start="2014-01", end="2025-12"):
    """Average monthly seasonal effect (in log points) for each calendar month.

    For each month I take the log change of the index and remove the 12-month average change
    of the same year, then average over the years. The 12 numbers add up to zero.
    """
    log_change = np.log(hicp).diff().loc[start:end]
    df = pd.DataFrame({"chg": log_change.values, "year": log_change.index.year, "month": log_change.index.month})
    df["chg"] = df["chg"] - df.groupby("year")["chg"].transform("mean")
    s = df.groupby("month")["chg"].mean()
    return s - s.mean()


def build_curve(hicp, swap_rates, season, last_month="2056-12"):
    """Expected HICP for every future month.

    Between two known points (the last published index, then each swap pillar) the monthly
    log change is  a + season[month],  with a chosen so the path hits the next pillar exactly.
    """
    known = hicp.loc[:"2026-10"]
    pillars = {BASE_MONTH + 12 * int(t): hicp[BASE_MONTH] * (1 + k / 100) ** t for t, k in swap_rates.items()}

    curve = known.copy()
    start = known.index[-1]
    for month, level in sorted(pillars.items()):
        months = pd.period_range(start + 1, month, freq="M")
        s = np.array([season[m.month] for m in months])
        a = (np.log(level) - np.log(curve[start]) - s.sum()) / len(months)
        path = curve[start] * np.exp(np.cumsum(a + s))
        curve = pd.concat([curve, pd.Series(path, index=months)])
        start = month

    # after the last pillar: keep the last trend, with seasonality
    months = pd.period_range(start + 1, last_month, freq="M")
    if len(months) > 0:
        s = np.array([season[m.month] for m in months])
        path = curve[start] * np.exp(np.cumsum(a + s))
        curve = pd.concat([curve, pd.Series(path, index=months)])
    return curve


def reference_index(curve, date):
    """Daily reference index of OAT€i: linear between HICP(M-3) and HICP(M-2)."""
    date = pd.Timestamp(date)
    m = pd.Period(date, "M")
    days_in_month = date.days_in_month
    i3, i2 = curve[m - 3], curve[m - 2]
    return i3 + (date.day - 1) / days_in_month * (i2 - i3)


def forward_yoy(curve, years, base_month=BASE_MONTH):
    """Forward year-on-year inflation for year 1..n of a swap/note traded today: HICP(t)/HICP(t-1) - 1."""
    return pd.Series({t: curve[base_month + 12 * t] / curve[base_month + 12 * (t - 1)] - 1 for t in years})


def realised_yoy(hicp, month_of_year=8):
    """Realised August-on-August inflation (the fixing used by a note traded in November)."""
    aug = hicp[hicp.index.month == month_of_year]
    return (aug / aug.shift(1) - 1).dropna()
