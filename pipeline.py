from pathlib import Path
import pandas as pd
import duckdb

BASE_DIR = Path(_file_).resolve().parent
RAW_DIR = BASE_DIR / "raw_files"
OUTPUT_FILE = BASE_DIR / "dockets_combined_clean.csv"
DB_FILE = BASE_DIR / "vuvl_database.duckdb"
NOTE_FILE = BASE_DIR / "privacy_verification.txt"

PERSONAL_COLUMNS = [
    "CONSUMER_NAME",
    "CONTACT",
    "PHONE",
    "ADDRESS"
]

def rebuild():
    files = sorted(RAW_DIR.glob("*.csv"))

    if not files:
        raise FileNotFoundError(
            "No CSV files found in raw_files folder."
        )

    frames = []

    for file in files:
        df = pd.read_csv(file)
        df.columns = df.columns.str.strip().str.upper()
        df = df.drop(
            columns=PERSONAL_COLUMNS,
            errors="ignore"
        )
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)

    # Verify personal columns are absent
    remaining = set(PERSONAL_COLUMNS) & set(combined.columns)

    if remaining:
        raise ValueError(f"Privacy check failed: {remaining}")

    # Rebuild database from scratch
    if DB_FILE.exists():
        DB_FILE.unlink()

    connection = duckdb.connect(str(DB_FILE))
    try:
        connection.register("clean_data", combined)
        connection.execute(
            "CREATE TABLE dockets AS SELECT * FROM clean_data"
        )
        count = connection.execute(
            "SELECT COUNT(*) FROM dockets"
        ).fetchone()[0]
    finally:
        connection.close()

    combined.to_csv(OUTPUT_FILE, index=False)

    NOTE_FILE.write_text(
        "VUVL Privacy Verification\n"
        "Personal columns removed before output.\n"
        "Clean CSV created successfully.\n"
        "DuckDB database rebuilt from scratch.\n"
        f"Database table: dockets\n"
        f"Records verified: {count}\n"
        "Verification scope: generated CSV and database schema.\n",
        encoding="utf-8"
    )

    print("Pipeline completed successfully!")
    print("Files processed:", len(files))
    print("Records:", count)
    print("Database rebuilt:", DB_FILE.name)
    print("Privacy verification note created.")

if _name_ == "_main_":
    rebuild()
