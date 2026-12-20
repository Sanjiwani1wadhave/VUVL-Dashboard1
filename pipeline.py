from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
OUTPUT_FILE = Path("dockets_combined_clean.csv")

def run_pipeline():
    files = list(RAW_DIR.glob("*.csv"))

    if not files:
        raise FileNotFoundError(
            "No raw CSV files found in data/raw"
        )

    frames = []

    for file in files:
        df = pd.read_csv(file)
        df.columns = df.columns.str.strip().str.upper()

        # Remove personal information
        df = df.drop(
            columns=["CONSUMER_NAME", "CONTACT",
                     "PHONE", "ADDRESS"],
            errors="ignore"
        )

        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)
    combined.to_csv(OUTPUT_FILE, index=False)

    print("Pipeline completed successfully!")
    print("Total records:", len(combined))
    print("Output:", OUTPUT_FILE)

if _name_ == "_main_":
    run_pipeline()
