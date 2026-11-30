import pandas as pd
import pyodbc

CSV_PATH = "data/raw/superstore.csv"
CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=LAPTOP-QRCGO3K8\SQLEXPRESS;"
    "DATABASE=fpa;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

# 1. Read the CSV (latin-1 avoids a common encoding error with this file)
df = pd.read_csv(CSV_PATH, encoding="latin-1")
print("Columns found:", list(df.columns))

# 2. Keep only what we need; Profit is deliberately dropped
df = df[["Row ID", "Order ID", "Order Date", "Category",
         "Sub-Category", "Sales", "Quantity", "Discount"]]
df.columns = ["row_id", "order_id", "order_date", "category",
              "sub_category", "sales", "quantity", "discount"]

# 3. Convert the date text into real dates (adjust format if your file differs)
df["order_date"] = pd.to_datetime(df["order_date"], format="%m/%d/%Y").dt.date

# 4. Recreate the table and bulk insert
with pyodbc.connect(CONN_STR) as conn:
    cur = conn.cursor()
    cur.fast_executemany = True
    cur.execute("DROP TABLE IF EXISTS dbo.stg_superstore;")
    cur.execute("""
        CREATE TABLE dbo.stg_superstore (
            row_id       INT,
            order_id     VARCHAR(30),
            order_date   DATE,
            category     VARCHAR(50),
            sub_category VARCHAR(50),
            sales        DECIMAL(18,4),
            quantity     INT,
            discount     DECIMAL(5,2)
        );
    """)
    rows = df.astype(object).where(df.notna(), None).values.tolist()
    cur.executemany(
        "INSERT INTO dbo.stg_superstore VALUES (?,?,?,?,?,?,?,?)", rows
    )
    conn.commit()
    print(f"Loaded {len(rows)} rows")