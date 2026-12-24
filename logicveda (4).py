import duckdb
import pandas as pd
from datetime import datetime
from pathlib import Path

con = duckdb.connect("logicveda.duckdb")

files = sorted(Path("/content/monthly_data").glob("*.csv"))
if not files:
    raise FileNotFoundError("No CSV files found")

file_path = files[0]
df = pd.read_csv(file_path)
rows_read = len(df)

con.register("temp_df", df)
con.execute("""
    CREATE OR REPLACE TABLE monthly_data AS
    SELECT * FROM temp_df
""")

rows_loaded = con.execute(
    "SELECT COUNT(*) FROM monthly_data"
).fetchone()[0]

rows_set_aside = rows_read - rows_loaded

con.execute("""
    CREATE TABLE IF NOT EXISTS run_log (
        file_name VARCHAR,
        run_time TIMESTAMP,
        rows_read BIGINT,
        rows_loaded BIGINT,
        rows_set_aside BIGINT
    )
""")

con.execute("""
    INSERT INTO run_log VALUES (?, ?, ?, ?, ?)
""", [file_path.name, datetime.now(),
      rows_read, rows_loaded, rows_set_aside])

print("Rows read:", rows_read)
print("Rows loaded:", rows_loaded)
print("Rows set aside:", rows_set_aside)
print("Verification:", rows_read == rows_loaded + rows_set_aside)
print(df.head())
print(df.columns.tolist())

con.execute("SELECT * FROM run_log").fetchdf().to_csv(
    "run_log.csv", index=False
)

con.unregister("temp_df")
con.close()
