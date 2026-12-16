# Euro inflation swaps, OAT€i and a 0% floor inflation note

An insurer wants to protect its liabilities against euro area inflation. The bank structures a **10-year note**
that pays the inflation of each year, **never less than 0%**, plus a fixed coupon, with **100% of the capital**
back at maturity. The real-life model is the Raiffeisen "Inflation Bond" (HICP coupon with a minimum, capital protected).

To price it, I take three steps:

1. I build the **euro inflation curve** from zero-coupon inflation swaps (Bloomberg, 23/11/2026).
2. I check it against the bond market: the four **OAT€i** (French inflation-linked bonds) and three nominal OATs.
3. I price the **note**: zero-coupon bond + year-on-year inflation swaps + floors at 0%, and I find the fixed coupon the bank can pay.

Then I look back: since 2004, did the swap market predict inflation correctly?

**Data:** Bloomberg screens on 23/11/2026 (EUSWI1-30, YAS and DES on four OAT€i and three OATs, EUSWI5/EUSWI10 monthly
2004-2026). ECB data portal (free): HICP excluding tobacco since 1996, AAA government curve on 20/11/2026.
The Bloomberg data stays out of the repository (licence).

---

## 1. The inflation curve

A zero-coupon inflation swap of maturity T pays at maturity

> **HICP(T) / HICP(0) − 1** against **(1 + K)^T − 1**

The index is HICP excluding tobacco, with a **3-month lag**: a swap traded in November 2026 starts from the August 2026 index
(103.66). So each swap rate gives me one point of the expected index: HICP(Aug 2026 + T) = 103.66 × (1 + K_T)^T.

Between two points I add the **seasonality** of the HICP (2014-2025). Prices drop in January and July (sales) and jump in March:

![Seasonality](results/02_seasonality.png)

| Tenor | Swap rate | Forward inflation in that year |
|---|---|---|
| 1y | 2.93% | 2.93% |
| 2y | 2.49% | 2.05% |
| 3y | 2.31% | 1.96% |
| 5y | 2.17% | 1.95% |
| 10y | 2.11% | 2.09% |
| 30y | 2.27% | 2.39% |

![Inflation curve](results/03_inflation_curve.png)

The market prices **2.9% inflation for next year** (HICP is at 4.0% in October 2026), then a quick return close to
the ECB target (1.95% to 2.1% between 2028 and 2036), and 2.2% to 2.4% in the long run.

---

## 2. Check with the bond market: the OAT€i

An OAT€i pays its real coupon and its capital multiplied by an **index ratio** (reference index of the day / reference
index at issue, interpolated between the HICP of M-3 and M-2). The capital is **floored at par**.

My yields match Bloomberg to 4 decimals for all seven bonds. The breakeven of a bond = nominal OAT yield − OAT€i real yield
(same maturity, nominal yields interpolated between the 2032, 2036 and 2057 OATs):

| Bond | Real yield | Bond breakeven | Swap rate | Swap − bond |
|---|---|---|---|---|
| OAT€i 0.1% 2031 | 2.02% | 2.17% | 2.19% | +2 bp |
| OAT€i 3.15% 2032 | 2.21% | 2.03% | 2.15% | +12 bp |
| OAT€i 1.8% 2040 | 2.92% | 1.93% | 2.14% | +21 bp |
| OAT€i 0.1% 2053 | 2.96% | 2.23% | 2.24% | +2 bp |

![Breakevens](results/04_breakevens_vs_swaps.png)

**Swaps price more inflation than bonds** (up to 21 bp on 2040). This is normal: an OAT€i is less liquid than a swap
and the buyer must fund it. A swap needs no cash. The 2040 bond is the cheapest: it is an old issue with few buyers.

Same result in price: when I discount the OAT€i cash flows with the swap inflation curve and the French nominal curve
(ECB AAA curve + a spread fitted on the three OATs, 104 bp at 5 years to 163 bp at 30 years), the model price is
higher than the market price by 0.16 (2031), 0.77 (2032) and 1.21 (2040) points. The 2053 is the exception (−1.4):
beyond 30 years my French curve is an extrapolation.

**Index ratio check:** with the ECB HICP data I find the Bloomberg index ratios within 0.03% for three bonds. The 2032 is 0.6% off:
it was issued in 2002, and the ECB series in base 2025 is not exactly the old index the AFT uses. For pricing I use the
Bloomberg index ratio of the day.

---

## 3. The note

**Term sheet** (my own product, inspired by Raiffeisen):

| | |
|---|---|
| Issuer | a bank funding at AAA + 1.00% (assumption) |
| Maturity | 10 years, issued 25/11/2026 at 100% |
| Coupon, every year | **max(HICP YoY, 0%) + fixed coupon** |
| HICP YoY | HICP ex tobacco of August / August of the year before (3-month lag) |
| Capital | 100% at maturity |
| Bank margin | 2% of notional |

**Building blocks.** Since max(YoY, 0) = YoY + max(0 − YoY, 0), the note is:

- a 10-year zero-coupon bond;
- 10 year-on-year inflation swaps (the client receives YoY inflation);
- 10 **floors at 0%** on YoY inflation (the client cannot lose when inflation is negative);
- a fixed annuity.

I price the floors with the **normal model (Bachelier)**. Bloomberg has no inflation volatility screen at my school,
so I use the standard deviation of HICP YoY since 2004: **1.96%**.

![Building blocks](results/05_note_building_blocks.png)

| Block | Value per 100 |
|---|---|
| Zero-coupon bond (10y rate 4.36%) | 64.66 |
| YoY inflation swaps | 16.98 |
| Floors at 0% | 1.15 |
| Bank margin | 2.00 |
| Left for the fixed coupon | 15.20 |

15.20 / 8.00 (annuity) = **1.90% per year**.

> **Coupon = max(HICP YoY, 0%) + 1.90%**, 10 years, 100% capital.

The floor costs only **14 bp of coupon per year**: the market expects about 2% inflation and the probability of a
negative year is about 15%. It is cheap protection, and it is what the client is afraid of after 2009 and 2020.

![Floors](results/06_floor_by_year.png)

**What changes the coupon most is the issuer's credit, not the vol:**

| Fixed coupon | Spread 0.5% | Spread 1.0% | Spread 1.5% |
|---|---|---|---|
| vol 0% | 1.54% | 2.05% | 2.56% |
| vol 1.96% | 1.39% | **1.90%** | 2.41% |
| vol 3% | 1.11% | 1.62% | 2.13% |

---

## 4. Does the floor help? History and scenarios

Since 1997 the August-on-August HICP was negative twice: **2009 (−0.31%)** and **2020 (−0.33%)**.

![HICP history](results/01_hicp_history.png)

| Scenario for the next 10 years | Average inflation | Years with floor | Note yield | Real yield | Without floor |
|---|---|---|---|---|---|
| Market forwards | 2.11% | 0 | 4.02% | 1.92% | 4.02% |
| Repeat 2013-2022 | 1.85% | 1 | 3.62% | 1.78% | 3.60% |
| Deflation 2028-2031 (−1% a year) | 0.92% | 4 | 3.21% | 2.29% | 2.81% |
| Energy shock (repeat 2021-2026) | 3.30% | 0 | 5.39% | 2.10% | 5.39% |

The real yield stays close to 2% in every scenario: the note does its job. The floor adds **0.40% a year** in the deflation case.

---

## 5. Did the swap market predict inflation? (2004-2026)

Every month I buy 5-year (or 10-year) inflation at the Bloomberg swap rate and compare with the inflation that really happened.

| | 5y swap | 10y swap |
|---|---|---|
| Start dates | Apr 2004 to Jan 2022 (214) | Apr 2004 to Jan 2017 (154) |
| Average swap rate | 1.58% | 1.96% |
| Average realised inflation | 1.99% | 1.70% |
| Inflation buyer wins | 40% of the time | 31% of the time |

![Swap vs realised](results/07_swap_vs_realised.png)

Two periods:

- **2004-2015: the market overestimated inflation.** The buyer lost every year, up to 5.4 points per 100 on the
  2011-2012 trades (inflation fell to 0.7% a year).
- **2016-2022: the market missed the energy shock.** A 5-year swap bought in 2020 at 0.67% delivered 4.0% a year:
  +18 points per 100.

The swap rate is not a forecast: it moves with the recent inflation and the market is surprised in both directions.

---

## How to run

```
pip install -r requirements.txt
python download_data.py      # ECB data (HICP, AAA curve)
python run_analysis.py       # tables and charts in results/
python -m pytest tests       # 5 checks
```

| File | What it does |
|---|---|
| `inflation.py` | HICP, seasonality, inflation curve from the swaps, OAT€i reference index |
| `bonds.py` | yields, French nominal curve, OAT€i pricing |
| `note.py` | the 0% floor note (Bachelier floors, fixed coupon, scenarios) |
| `backtest.py` | swap rate vs realised inflation |
| `plots.py` | charts |
| `run_analysis.py` | runs everything, output in `results/console_output.txt` |

Bloomberg files expected in `data/bloomberg/` (not published): `euswi_curve_2026-11-23.csv`, `oatei_2026-11-23.csv`,
`oat_nominal_2026-11-23.csv`, `euswi5_monthly_2004_2026.csv`, `euswi10_monthly_2004_2026.csv`.
