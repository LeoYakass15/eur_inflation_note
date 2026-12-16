"""Simple checks: the curve reprices the swaps, my yields match Bloomberg, the floor formula matches a simulation."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

import bonds
import inflation as inf
import note

hicp = inf.load_hicp()
swaps = pd.read_csv("data/bloomberg/euswi_curve_2026-11-23.csv")
rates = dict(zip(swaps["tenor"], swaps["last"]))
season = inf.seasonality(hicp)
curve = inf.build_curve(hicp, rates, season)


def test_seasonality_adds_up_to_zero():
    assert abs(season.sum()) < 1e-12


def test_curve_reprices_every_swap():
    for t, k in rates.items():
        assert abs(curve[inf.BASE_MONTH + 12 * t] / hicp[inf.BASE_MONTH] - (1 + k / 100) ** t) < 1e-10


def test_yields_match_bloomberg():
    for f, col in [("data/bloomberg/oat_nominal_2026-11-23.csv", "yield"), ("data/bloomberg/oatei_2026-11-23.csv", "real_yield")]:
        for _, b in pd.read_csv(f).iterrows():
            assert abs(bonds.yield_from_price(b["coupon"], b["maturity"], b["clean_price"]) - b[col]) < 1e-3


def test_floor_formula_matches_simulation():
    rng = np.random.default_rng(0)
    x = 0.02 + 0.0196 * rng.standard_normal(2_000_000)
    assert abs(np.maximum(0 - x, 0).mean() - note.bachelier_floor(0.02, 0.0, 0.0196)) < 5e-5


def test_floor_parity():
    # max(y, 0) = y + max(-y, 0): coupon with floor = swap + floor
    f, sd = 0.02, 0.0196
    expected = f + note.bachelier_floor(f, 0.0, sd)
    rng = np.random.default_rng(1)
    x = f + sd * rng.standard_normal(2_000_000)
    assert abs(np.maximum(x, 0).mean() - expected) < 5e-5
