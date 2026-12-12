from pathlib import Path

import numpy as np
import pandas as pd

from db import get_connection

EVENTS_CSV = Path(__file__).resolve().parent.parent / "data" / "events.csv"

ACCOUNTS = [
    (1, "Revenue", "revenue"), (2, "COGS", "cogs"),
    (3, "Marketing", "opex"), (4, "Staff Costs", "opex"),
    (5, "Logistics", "opex"), (6, "Admin & IT", "opex"),
]

# Planning assumptions (all synthetic)
LOGISTICS_PCT = 0.04
MARKETING_PCT = 0.04
STAFF_BASE, STAFF_GROWTH = 3000.0, 0.03   # per month in 2014, +3% a year
ADMIN_BASE, ADMIN_INFL = 1200.0, 0.02     # per month in 2014, +2% a year
ACTUAL_NOISE, BUDGET_NOISE = 0.02, 0.015


def build_pl(drivers, events, seed=43):
    """Return date_key, account_key, actual, budget (one row per month x account)."""
    rng = np.random.default_rng(seed)
    d = drivers.copy()
    d["date_key"] = d["date_key"].astype(int)

    # Undo cost events to recover the baseline (pre-event) unit cost
    ev = events.copy()
    ev["date_key"] = pd.to_datetime(ev["month_start"]).dt.strftime("%Y%m%d").astype(int)
    ev["category_key"] = pd.to_numeric(ev["category_key"], errors="coerce")
    cost_ev = ev.loc[ev["cost_pct"] != 0, ["date_key", "category_key", "cost_pct"]]
    d = d.merge(cost_ev, on=["date_key", "category_key"], how="left")
    d["cost_pct"] = d["cost_pct"].fillna(0)
    d["base_unit_cost"] = d["unit_cost"] / (1 + d["cost_pct"] / 100)

    d["cogs"] = d["volume"] * d["unit_cost"]
    d["base_rev"] = d["real_volume"] * d["real_price"]
    d["base_cogs"] = d["real_volume"] * d["base_unit_cost"]
    m = (d.groupby("date_key")
          .agg(rev=("revenue", "sum"), cogs=("cogs", "sum"),
               base_rev=("base_rev", "sum"), base_cogs=("base_cogs", "sum"))
          .reset_index())
    n = len(m)
    year_idx = (m["date_key"] // 10000 - m["date_key"].min() // 10000).to_numpy()

    def noise(sd):
        return 1 + np.clip(rng.normal(0, sd, n), -3 * sd, 3 * sd)

    # BUDGET = pre-event baseline x small error
    b_rev = m["base_rev"] * noise(BUDGET_NOISE)
    b_cogs = b_rev * (m["base_cogs"] / m["base_rev"])
    b_log = b_rev * LOGISTICS_PCT
    b_mkt = b_rev * MARKETING_PCT
    b_staff = STAFF_BASE * (1 + STAFF_GROWTH) ** year_idx
    b_admin = ADMIN_BASE * (1 + ADMIN_INFL) ** year_idx

    # ACTUAL
    a_rev, a_cogs = m["rev"], m["cogs"]
    a_log = a_rev * LOGISTICS_PCT * noise(ACTUAL_NOISE)
    a_mkt = b_rev * MARKETING_PCT * noise(ACTUAL_NOISE)   # planned spend, not driven by event sales
    a_staff = b_staff * noise(ACTUAL_NOISE)
    a_admin = b_admin * noise(ACTUAL_NOISE)

    # E4: one-off opex overspend
    for _, e in ev[ev["type"] == "opex_overspend"].iterrows():
        if pd.isna(e["amount"]):
            raise ValueError(f"{e['event_id']} needs an amount in events.csv")
        a_mkt = np.where(m["date_key"] == e["date_key"], a_mkt + float(e["amount"]), a_mkt)

    cols = {1: (a_rev, b_rev), 2: (a_cogs, b_cogs), 3: (a_mkt, b_mkt),
            4: (a_staff, b_staff), 5: (a_log, b_log), 6: (a_admin, b_admin)}
    out = [pd.DataFrame({"date_key": m["date_key"], "account_key": k,
                         "actual": np.round(np.asarray(a, float), 2),
                         "budget": np.round(np.asarray(b, float), 2)})
           for k, (a, b) in cols.items()]
    return (pd.concat(out, ignore_index=True)
              .sort_values(["date_key", "account_key"]).reset_index(drop=True))


def main():
    events = pd.read_csv(EVENTS_CSV)
    with get_connection() as conn:
        drivers = pd.read_sql(
            "SELECT date_key, category_key, volume, price, unit_cost, revenue, "
            "real_volume, real_price FROM dbo.fact_drivers", conn)
        pl = build_pl(drivers, events)

        cur = conn.cursor()
        cur.fast_executemany = True
        cur.execute("DROP TABLE IF EXISTS dbo.fact_pl;")
        cur.execute("DROP TABLE IF EXISTS dbo.dim_account;")
        cur.execute("""
            CREATE TABLE dbo.dim_account (
                account_key  INT         NOT NULL PRIMARY KEY,
                account_name VARCHAR(50) NOT NULL,
                account_type VARCHAR(10) NOT NULL
            );""")
        cur.executemany("INSERT INTO dbo.dim_account VALUES (?,?,?)", ACCOUNTS)
        cur.execute("""
            CREATE TABLE dbo.fact_pl (
                date_key    INT           NOT NULL,
                account_key INT           NOT NULL,
                actual      DECIMAL(18,2) NOT NULL,
                budget      DECIMAL(18,2) NULL,
                forecast    DECIMAL(18,2) NULL,   -- filled on Day 7
                PRIMARY KEY (date_key, account_key)
            );""")
        rows = [(int(r.date_key), int(r.account_key), float(r.actual), float(r.budget))
                for r in pl.itertuples()]
        cur.executemany(
            "INSERT INTO dbo.fact_pl (date_key, account_key, actual, budget) VALUES (?,?,?,?)",
            rows)
        conn.commit()
        print(f"Loaded {len(rows)} rows into fact_pl")


if __name__ == "__main__":
    main()