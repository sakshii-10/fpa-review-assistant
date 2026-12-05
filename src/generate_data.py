import pandas as pd
import numpy as np
from db import get_connection

conn = get_connection()

df = pd.read_sql("SELECT * FROM dbo.v_fact_drivers order by cat_key, month_start", conn)
df = df[["month_start", "cat_key", "volume", "revenue", "price"]]
df["month_start"] = pd.to_datetime(df["month_start"])

rng = np.random.default_rng(42)
cr={1:0.62,2:0.68,3:0.71,4:0.67,5:0.65}
cost_ratio=df["cat_key"].map(cr)

noise=rng.uniform(-0.02, 0.02, size=len(df))
df['unit_cost']=df["price"]*cost_ratio*(1+noise)

df["real_price"]=df["price"].copy()
df["real_volume"]=df["volume"].copy()

print(df.shape)      # (rows, columns)
print(df.head())     # first 5 rows
print((1 - df["unit_cost"] / df["price"]).describe())
print(df["unit_cost"].sum())

# ---------- d. plant the events ----------
events = pd.read_csv("data/events.csv")
events["month_start"] = pd.to_datetime(events["month_start"])   # fixed: events, not df
df["event_id"] = pd.Series([None] * len(df), dtype="object")
df["volume"] = df["volume"].astype(float)

for _, e in events.iterrows():
    if e["type"] == "opex_overspend":       # no category, handled on Day 4
        continue

    mask = (df["month_start"] == e["month_start"]) & (df["cat_key"] == int(e["category_key"]))
    print(e["event_id"], "rows matched:", mask.sum())   # must be 1

    df.loc[mask, "volume"]    *= 1 + e["volume_pct"] / 100
    df.loc[mask, "price"]     *= 1 + e["price_pct"] / 100
    df.loc[mask, "unit_cost"] *= 1 + e["cost_pct"] / 100
    df.loc[mask, "event_id"]   = e["event_id"]

# ---------- e. whole units, then recompute revenue ----------
df["volume"] = df["volume"].round().astype(int)
df["revenue"] = df["volume"] * df["price"]

# ---------- f. write to dbo.fact_drivers ----------
out = pd.DataFrame({
    "date_key":     df["month_start"].dt.strftime("%Y%m%d").astype(int),
    "category_key": df["cat_key"],
    "volume":       df["volume"],
    "price":        df["price"],
    "unit_cost":    df["unit_cost"],
    "revenue":      df["revenue"],
    "real_volume":  df["real_volume"],
    "real_price":   df["real_price"],
    "event_id":     df["event_id"],
})

rows = out.astype(object).where(out.notna(), None).values.tolist()

cursor = conn.cursor()
cursor.execute("IF OBJECT_ID('dbo.fact_drivers', 'U') IS NOT NULL DROP TABLE dbo.fact_drivers")
cursor.execute("""
    CREATE TABLE dbo.fact_drivers (
        date_key      INT            NOT NULL,
        category_key  INT            NOT NULL,
        volume        INT            NOT NULL,
        price         DECIMAL(18,6)  NOT NULL,
        unit_cost     DECIMAL(18,6)  NOT NULL,
        revenue       DECIMAL(18,4)  NOT NULL,
        real_volume   INT            NOT NULL,
        real_price    DECIMAL(18,6)  NOT NULL,
        event_id      VARCHAR(10)    NULL
    )
""")
cursor.fast_executemany = True
cursor.executemany(
    "INSERT INTO dbo.fact_drivers VALUES (?,?,?,?,?,?,?,?,?)",
    rows
)
conn.commit()
conn.close()
print("fact_drivers loaded:", len(rows), "rows")