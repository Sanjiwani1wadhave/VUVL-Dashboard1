from pathlib import Path
import pandas as pd
import duckdb

# Always use the folder where this script is saved.
# This avoids accidentally looking in C:\\Windows\\System32 or another working directory.
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "raw_files"
OUTPUT_FILE = BASE_DIR / "dockets_combined_clean.csv"
DB_FILE = BASE_DIR / "vuvl_database.duckdb"
NOTE_FILE = BASE_DIR / "privacy_verification.txt"

PERSONAL_COLUMNS = [
    "CONSUMER_NAME",
    "CONTACT",
    "PHONE",
    "ADDRESS",
]


def rebuild():
    if not RAW_DIR.is_dir():
        raise FileNotFoundError(
            f"Input folder not found: {RAW_DIR}\n"
            "Create a folder named 'raw_files' next to this script "
            "and put your source CSV files inside it."
        )

    files = sorted(
        (p for p in RAW_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".csv"),
        key=lambda p: p.name.lower(),
    )

    if not files:
        raise FileNotFoundError(
            f"No CSV files found in: {RAW_DIR}\n"
            "Put at least one .csv file in the raw_files folder, then run this script again."
        )

    frames = []

    for file in files:
        df = pd.read_csv(file)
        df.columns = df.columns.astype(str).str.strip().str.upper()
        df = df.drop(columns=PERSONAL_COLUMNS, errors="ignore")
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)

    # Verify that the configured personal columns are absent.
    remaining = set(PERSONAL_COLUMNS).intersection(combined.columns)
    if remaining:
        raise ValueError(f"Privacy check failed; columns remain: {sorted(remaining)}")

    # Rebuild the database from scratch.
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

    combined.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    NOTE_FILE.write_text(
        "VUVL Privacy Verification\\n"
        "Configured personal columns removed before output.\\n"
        "Clean CSV created successfully.\\n"
        "DuckDB database rebuilt from scratch.\\n"
        "Database table: dockets\\n"
        f"Records verified: {count}\\n"
        "Verification scope: generated CSV and database schema.\\n",
        encoding="utf-8",
    )

    print("Pipeline completed successfully!")
    print("Input folder:", RAW_DIR)
    print("Files processed:", len(files))
    print("Records:", count)
    print("Clean CSV:", OUTPUT_FILE.name)
    print("Database rebuilt:", DB_FILE.name)
    print("Privacy verification note created:", NOTE_FILE.name)


if __name__ == "__main__":
    rebuild()
