"""Load data/clean/lc_test.csv into Supabase as demo data.

Run from the project folder, inside the venv:
  pip install supabase pandas python-dotenv
  python load_lending_club.py data\\clean\\lc_test.csv
  python load_lending_club.py data\\clean\\lc_test.csv --limit 5000   (optional: load fewer rows)

.env must contain SUPABASE_URL and SUPABASE_KEY (the SECRET key; never commit .env).
"""
import argparse, os
import numpy as np
import pandas as pd

COLS = ["loan_amnt","term_months","purpose","annual_inc","dti","revol_util","open_acc","fico",
        "delinq_2yrs","emp_years","home_ownership","issue_year","int_rate","installment","profit",
        "default","inq_last_6mths","pub_rec","revol_bal","total_acc","credit_hist_years",
        "verification_status","pd_raw","pd_cal"]
INT_COLS = ["term_months", "issue_year"]


def prepare(df: pd.DataFrame) -> list[dict]:
    missing = [c for c in COLS if c not in df.columns]
    if missing:
        raise SystemExit(f"CSV is missing columns: {missing}")
    out = df[COLS].copy().rename(columns={"default": "defaulted"})
    out["defaulted"] = out["defaulted"].astype(float).astype("Int64").astype(object).map(
        lambda v: None if pd.isna(v) else bool(v))
    out.insert(0, "reference", [f"LC-T-{i + 1:06d}" for i in range(len(out))])
    out["source"] = "demo"
    for c in INT_COLS:
        out[c] = out[c].astype("Int64").astype(object)
    out = out.replace([np.inf, -np.inf], np.nan)
    out = out.astype(object).where(out.notna(), None)
    rows = out.to_dict("records")
    for r in rows:                       # plain Python types so JSON works
        for k, v in r.items():
            if isinstance(v, (np.integer,)):  r[k] = int(v)
            elif isinstance(v, (np.floating,)): r[k] = float(v)
            elif v is pd.NA: r[k] = None
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()

    from dotenv import load_dotenv
    from supabase import create_client
    load_dotenv()
    sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])

    df = pd.read_csv(a.csv)
    if a.limit:
        df = df.head(a.limit)
    rows = prepare(df)
    print(f"Prepared {len(rows)} rows. Loading...")
    for i in range(0, len(rows), 500):
        sb.table("applications").upsert(rows[i:i + 500], on_conflict="reference").execute()
        print(f"loaded {min(i + 500, len(rows))}/{len(rows)}")
    print("Done. All rows tagged source='demo'.")