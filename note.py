"""10-year EUR inflation note with a 0% floor, 100% capital at maturity.

Coupon paid every 25 November, year i = 1..10:
    coupon_i = max(YoY_i, 0%) + fixed add-on
    YoY_i    = HICP ex tobacco (August of year i) / HICP (August of year i-1) - 1   (3-month lag, like the swaps)

Decomposition for the bank:
    note = zero-coupon bond + 10 year-on-year inflation swaps (receive YoY) + 10 YoY floors at 0% + fixed annuity
because  max(YoY, 0) = YoY + max(0 - YoY, 0).
"""
import numpy as np
import pandas as pd
from scipy.stats import norm

YEARS = range(1, 11)


def bachelier_floor(forward, strike, sd):
    """Normal-model floor: E[max(strike - X, 0)] with X ~ N(forward, sd^2). Everything in decimals."""
    d = (strike - forward) / sd
    return (strike - forward) * norm.cdf(d) + sd * norm.pdf(d)


def yoy_vol(hicp, start="2004-01", end="2026-10"):
    """Standard deviation of YoY inflation since 2004 (decimals).

    Bloomberg has no inflation volatility screen at my school, so I use this one number as the normal
    vol of every YoY fixing. Inflation always comes back towards its average, so I do not let the
    uncertainty grow with the square root of time.
    """
    yoy = (hicp / hicp.shift(12) - 1).dropna().loc[start:end]
    return yoy.std()


def price_note(fwd_yoy, discount, sigma, strike=0.0):
    """Value of each building block per 100 of notional.

    fwd_yoy : Series of forward YoY inflation for years 1..10 (decimals)
    discount: function t -> discount factor of the issuer
    """
    rows = []
    for i in YEARS:
        df = discount(i)
        sd = max(sigma, 1e-9)
        f = fwd_yoy[i]
        rows.append({"year": i, "fwd_yoy_%": 100 * f, "df": df,
                     "pv_yoy_swap": 100 * df * f,
                     "pv_floor": 100 * df * bachelier_floor(f, strike, sd),
                     "prob_floor_%": 100 * norm.cdf((strike - f) / sd)})
    table = pd.DataFrame(rows).set_index("year")
    blocks = {"zero_coupon": 100 * discount(10),
              "yoy_swaps": table["pv_yoy_swap"].sum(),
              "floors": table["pv_floor"].sum(),
              "annuity": sum(discount(i) for i in YEARS)}
    return table, blocks


def fixed_add_on(blocks, issue_price=100.0, margin=2.0):
    """Fixed coupon (in % per year) the bank can add on top of max(YoY, 0) after keeping its margin."""
    left = issue_price - margin - blocks["zero_coupon"] - blocks["yoy_swaps"] - blocks["floors"]
    return left / blocks["annuity"]


def note_coupons(yoy_path, add_on):
    """Coupons (in %) paid by the note for a given path of YoY inflation (decimals)."""
    return np.maximum(np.asarray(yoy_path), 0.0) * 100 + add_on


def irr(coupons, price=100.0):
    """Annual yield of the note bought at `price`, with coupons in % and 100 back at maturity."""
    from scipy.optimize import brentq
    cfs = np.array(coupons, dtype=float)
    cfs[-1] += 100
    n = np.arange(1, len(cfs) + 1)
    return 100 * brentq(lambda y: np.sum(cfs / (1 + y) ** n) - price, -0.5, 1.0)
