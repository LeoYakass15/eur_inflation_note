"""Download the free ECB data used by the project (run once).

- HICP euro area excluding tobacco (the index of OAT€i and EUR inflation swaps), monthly, 2025 = 100
- ECB AAA government spot curve, 3 months to 30 years, on the last date before 23/11/2026
"""
import io
import urllib.request

import pandas as pd

ECB = "https://data-api.ecb.europa.eu/service/data/"


def ecb_series(key, start=None):
    url = ECB + key + "?format=csvdata"
    if start:
        url += "&startPeriod=" + start
    text = urllib.request.urlopen(url, timeout=60).read().decode()
    df = pd.read_csv(io.StringIO(text))
    return df[["TIME_PERIOD", "OBS_VALUE"]]


# 1. HICP excluding tobacco
hicp = ecb_series("HICP/M.U2.N.X02300.4D0.INX")
hicp.columns = ["month", "hicp_xt"]
hicp.to_csv("data/hicp_xt.csv", index=False)
print("HICP ex tobacco:", hicp["month"].iloc[0], "to", hicp["month"].iloc[-1], "last =", hicp["hicp_xt"].iloc[-1])

# 2. AAA spot curve (last available date before 23/11/2026), all tenors in one request
tenors = ["3M", "6M"] + [f"{y}Y" for y in range(1, 31)]
key = "YC/B.U2.EUR.4F.G_N_A.SV_C_YM." + "+".join("SR_" + t for t in tenors)
url = ECB + key + "?format=csvdata&startPeriod=2026-11-13&endPeriod=2026-11-20"
df = pd.read_csv(io.StringIO(urllib.request.urlopen(url, timeout=120).read().decode()))
last_date = df["TIME_PERIOD"].max()
df = df[df["TIME_PERIOD"] == last_date]
rows = []
for t in tenors:
    years = int(t[:-1]) / 12 if t.endswith("M") else int(t[:-1])
    spot = df.loc[df["DATA_TYPE_FM"] == "SR_" + t, "OBS_VALUE"].iloc[0]
    rows.append({"date": last_date, "tenor": years, "spot": spot})
curve = pd.DataFrame(rows)
curve.to_csv("data/ecb_aaa_curve.csv", index=False)
print("AAA curve on", last_date, ": 10y =", round(curve.loc[curve.tenor == 10, "spot"].iloc[0], 3), "%")
