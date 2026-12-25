"""Load the datasets and split them without leaking."""
import hashlib
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parent.parent
KAGGLE_CSV = ROOT / "data/raw/fake_job_postings.csv"
KAGGLE_SHA256 = "59253295129d8b6a27607f9904f7d4ddf4dbb0ee35e079c7eb51b58b5e62bf60"
SYNTHETIC_CSV = ROOT / "data/india_synthetic.csv"
MY_CSV = ROOT / "data/my_messages.csv"
REAL_CSV = ROOT / "data/india_real.csv"  # real messages quoted on public pages, with their source
TEXT_COLUMNS = ["title", "company_profile", "description", "requirements", "benefits"]
SEED = 42


def load_kaggle(path: Path = KAGGLE_CSV) -> pd.DataFrame:
    if not path.exists():
        raise SystemExit(f"{path} is missing. Run: python -m detector.download")
    if hashlib.sha256(path.read_bytes()).hexdigest() != KAGGLE_SHA256:
        raise SystemExit(f"{path} is not the expected Kaggle file (checksum differs).")
    raw = pd.read_csv(path)
    out = pd.DataFrame(
        {
            "text": raw[TEXT_COLUMNS].fillna("").agg("\n".join, axis=1),
            "label": raw["fraudulent"],
        }
    )
    # Scammers repost one ad many times. Copies share a group so that they can
    # never sit on both sides of a split.
    body = raw["description"].fillna("").str.lower().str.replace(r"\W+", " ", regex=True).str.strip()
    out["group"] = pd.factorize(body)[0]
    return out


def split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """80% train, 20% test: same share of fakes in each, no ad in both."""
    folds = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
    train, test = next(folds.split(df, df["label"], df["group"]))
    return df.iloc[train].reset_index(drop=True), df.iloc[test].reset_index(drop=True)


def load_messages(path: Path) -> pd.DataFrame:
    """A CSV with columns text,label where label is 'scam' or 'real'."""
    if not path.exists():
        return pd.DataFrame({"text": [], "label": []})
    df = pd.read_csv(path, encoding="utf-8-sig")  # Excel adds an invisible mark at the start
    unknown = set(df["label"]) - {"scam", "real"}
    if unknown:
        raise SystemExit(f"{path}: label must be 'scam' or 'real', found {unknown}")
    df["label"] = (df["label"] == "scam").astype(int)
    return df


def split_real(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """About 2/3 dev, 1/3 locked test, split by source page.

    Several messages can come from one complaint page or one chat. They share a
    group, so a near-copy can never be on both sides.
    """
    df = df.assign(group=pd.factorize(df["source"])[0])
    folds = StratifiedGroupKFold(3, shuffle=True, random_state=SEED)
    dev, test = next(folds.split(df, df["label"], df["group"]))
    return df.iloc[dev].reset_index(drop=True), df.iloc[test].reset_index(drop=True)
