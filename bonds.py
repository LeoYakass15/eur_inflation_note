"""Nominal OAT and OAT€i: cash flows, yields, the French discount curve and pricing with the swap curve."""
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from inflation import VALUATION, reference_index


def year_frac(d1, d2):
    return (pd.Timestamp(d2) - pd.Timestamp(d1)).days / 365.0


def coupon_dates(maturity, settle=VALUATION):
    """Annual coupon dates after the settlement date (same day and month as the maturity)."""
    maturity = pd.Timestamp(maturity)
    dates = []
    d = maturity
    while d > settle:
        dates.append(d)
        d = d - pd.DateOffset(years=1)
    return sorted(dates), d          # d = last coupon date before settlement


def accrued(coupon, maturity, settle=VALUATION):
    """ACT/ACT annual accrued interest, per 100 of face."""
    dates, last = coupon_dates(maturity, settle)
    return coupon * (settle - last).days / (dates[0] - last).days


def price_from_yield(coupon, maturity, y, settle=VALUATION):
    """Dirty price per 100 (annual coupons, ACT/ACT, French convention)."""
    dates, last = coupon_dates(maturity, settle)
    w = (dates[0] - settle).days / (dates[0] - last).days          # fraction of the first period left
    n = np.arange(len(dates))
    cfs = np.full(len(dates), coupon)
    cfs[-1] += 100
    return np.sum(cfs / (1 + y / 100) ** (n + w))


def yield_from_price(coupon, maturity, clean, settle=VALUATION):
    dirty = clean + accrued(coupon, maturity, settle)
    return brentq(lambda y: price_from_yield(coupon, maturity, y, settle) - dirty, -5, 20)


# ---------- French nominal discount curve = ECB AAA curve + a spread fitted on the 3 nominal OATs ----------

def aaa_rate(aaa, t):
    """AAA zero rate (in %, continuous compounding as published by the ECB) at maturity t years."""
    return np.interp(t, aaa["tenor"], aaa["spot"])


def price_with_curve(coupon, maturity, zero_rate):
    """Dirty price of a nominal bond with a zero curve  zero_rate(t) in %."""
    dates, _ = coupon_dates(maturity)
    t = np.array([year_frac(VALUATION, d) for d in dates])
    cfs = np.full(len(dates), coupon)
    cfs[-1] += 100
    return np.sum(cfs * np.exp(-zero_rate(t) / 100 * t))


def fit_french_spreads(oats, aaa):
    """Z-spread of each nominal OAT over the AAA curve (one number per bond, in %)."""
    spreads = []
    for _, b in oats.iterrows():
        dirty = b["clean_price"] + accrued(b["coupon"], b["maturity"])
        z = brentq(lambda s: price_with_curve(b["coupon"], b["maturity"], lambda t: aaa_rate(aaa, t) + s) - dirty, -3, 5)
        spreads.append(z)
    out = oats[["name", "maturity"]].copy()
    out["years"] = [year_frac(VALUATION, m) for m in oats["maturity"]]
    out["z_spread"] = spreads
    return out


def french_curve(aaa, spreads):
    """Zero rate function for France: AAA curve + spread interpolated between the 3 OATs (flat outside)."""
    return lambda t: aaa_rate(aaa, t) + np.interp(t, spreads["years"], spreads["z_spread"])


# ---------- OAT€i ----------

def linker_index_ratio(curve, base_date, date):
    """Index ratio = reference index of the day / reference index of the base date."""
    return reference_index(curve, date) / reference_index(curve, base_date)


def linker_model_price(bond, curve, zero_rate):
    """Real dirty price of an OAT€i using the inflation curve (swaps) and the French nominal curve.

    Each coupon is paid on  coupon x index ratio(date), the redemption on  max(index ratio, 1) x 100.
    Index ratio(date) = today's Bloomberg index ratio x reference index(date) / reference index(today).
    I discount these nominal cash flows and divide by today's index ratio to get back a real price.
    """
    dates, _ = coupon_dates(bond["maturity"])
    ref_today = reference_index(curve, VALUATION)
    pv = 0.0
    for i, d in enumerate(dates):
        ratio = bond["index_ratio"] * reference_index(curve, d) / ref_today
        cf = bond["coupon"] * ratio
        if i == len(dates) - 1:
            cf += 100 * max(ratio, 1.0)
        t = year_frac(VALUATION, d)
        pv += cf * np.exp(-zero_rate(t) / 100 * t)
    return pv / bond["index_ratio"]
