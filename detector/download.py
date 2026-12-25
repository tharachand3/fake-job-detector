"""Download the Kaggle dataset from a public GitHub copy and check it is the real file.

    python -m detector.download

Original: https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction
"""
import hashlib
import urllib.request

from detector.data import KAGGLE_CSV, KAGGLE_SHA256

URL = (
    "https://raw.githubusercontent.com/Anshupriya2694/Fake-Job-Posting-Prediction"
    "/master/data/fake_job_postings.csv"
)


def main():
    print("Downloading 50 MB...")
    with urllib.request.urlopen(URL) as response:
        content = response.read()
    if hashlib.sha256(content).hexdigest() != KAGGLE_SHA256:
        raise SystemExit("The download is not the expected file, so it was not saved.")
    KAGGLE_CSV.parent.mkdir(parents=True, exist_ok=True)
    KAGGLE_CSV.write_bytes(content)
    print(f"Saved {KAGGLE_CSV}")


if __name__ == "__main__":
    main()
