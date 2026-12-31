"""Data loading, cleaning and filtering."""
from pathlib import Path
import numpy as np
import pandas as pd


def load_raw(folder="data"):
    """Stack every CSV in data/, so yearly files can keep their original names."""
    files = sorted(Path(__file__).parent.joinpath(folder).glob("*.csv"))
    if not files:
        raise FileNotFoundError("Put your CSV file(s) inside the data/ folder.")
    frames = [pd.read_csv(f, encoding_errors="replace").assign(source_file=f.stem) for f in files]
    return pd.concat(frames, ignore_index=True)


def clean(df):
    """Return (clean data, report of what was done)."""
    report = [f"Raw data: {len(df):,} rows, {df.shape[1]} columns",
              f"Missing values: {int(df.isna().sum().sum()):,}"]
    df = df.copy()
    df.columns = df.columns.str.strip()
    df = df.dropna(axis=1, how="all")
    n = len(df)
    df = df.drop_duplicates()
    report.append(f"Exact duplicate rows removed: {n - len(df):,}")

    # Turn text such as "45%" or "1,200" into numbers when most values allow it
    for c in df.select_dtypes("object"):
        text = df[c].str.strip()
        number = pd.to_numeric(text.str.replace("[%,]", "", regex=True), errors="coerce")
        df[c] = number if number.notna().sum() > 0.8 * text.notna().sum() else text
    for c in df.select_dtypes("object"):
        df[c] = df[c].fillna("Unknown").astype(str)
    for c in df.select_dtypes("number"):
        df[c] = df[c].fillna(df[c].median())
    report.append("Number-like text converted; text gaps set to 'Unknown', numeric gaps to the median")

    year = next((c for c in df.columns if c.lower() == "year"), None)
    if year:
        text = df[year].astype(str).str.extract(r"((?:19|20)\d{2})")[0]
        df.insert(0, "year_date", pd.to_datetime(text, format="%Y", errors="coerce"))
        report.append("Built year_date from the year column")
    report.append(f"Clean data: {len(df):,} rows")
    return df.reset_index(drop=True), report


def column_types(df):
    dates = df.select_dtypes("datetime").columns.tolist()
    nums = df.select_dtypes(np.number).columns.tolist()
    cats = [c for c in df.select_dtypes(["object", "category", "bool"]).columns
            if df[c].nunique() > 1]
    return dates, nums, cats


def apply_filters(df, date_col=None, dates=None, isin=None, ranges=None, search=""):
    mask = pd.Series(True, index=df.index)
    if date_col and dates and len(dates) == 2:
        start, end = pd.to_datetime(dates[0]), pd.to_datetime(dates[1])
        mask &= df[date_col].between(start, end)
    for col, values in (isin or {}).items():
        if values:
            mask &= df[col].isin(values)
    for col, (low, high) in (ranges or {}).items():
        mask &= df[col].between(low, high)
    if search:
        hit = pd.Series(False, index=df.index)
        for col in df.select_dtypes("object"):
            hit |= df[col].str.contains(search, case=False, regex=False, na=False)
        mask &= hit
    return df[mask]
