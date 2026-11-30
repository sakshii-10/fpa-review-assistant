import pyodbc

print("Drivers:", pyodbc.drivers())

conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=LAPTOP-QRCGO3K8\SQLEXPRESS;"
    "DATABASE=fpa;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

with pyodbc.connect(conn_str) as conn:
    print("Result:", conn.cursor().execute("SELECT 1").fetchone()[0])