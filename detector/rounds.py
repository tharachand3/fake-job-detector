"""Retrain in rounds on real Indian messages and compare them fairly.

    python -m detector.rounds

The real messages are split once, by source page, into a dev part and a locked
test part. Every round is judged by 5-fold cross-validation on the dev part
only. The test part is scored once, at the end, for the round that ships.
Each round changes one thing, so a change in the score has one cause.
"""
import json

import joblib

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import average_precision_score, precision_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold

from detector.data import MY_CSV, REAL_CSV, ROOT, SEED, SYNTHETIC_CSV, load_kaggle, load_messages, split, split_real
from detector.features import build_model
from detector.train import MODEL_PATH, fit

# Short and polite, no clue in it, and genuine. The old model gave it 84.
POLITE = "Kindly send your resume for the customer service job. Our manager will meet you at the office on Friday."

ROUNDS = [
    # (name, what changed, use synthetic, use real dev, India share)
    ("Round 0", "Shipped model: Kaggle + 80 synthetic messages", True, False, 0.2),
    ("Round 1", "+ real messages, same weight as before (20%)", True, True, 0.2),
    ("Round 2", "Real messages weigh more (35%)", True, True, 0.35),
    ("Round 3", "Drop the synthetic messages, keep real ones (35%)", False, True, 0.35),
]
SHIPS = "Round 2"  # chosen on the dev scores alone, before the test part was scored


def train_round(kaggle, synthetic, real_rows, use_synthetic, share):
    india = pd.concat([synthetic if use_synthetic else synthetic.iloc[:0], real_rows], ignore_index=True)
    return fit(build_model(), kaggle, india[["text", "label"]], share=share)


def at(y, scores, threshold):
    flagged = scores >= threshold
    return {
        "precision": float(precision_score(y, flagged, zero_division=0)),
        "recall": float(recall_score(y, flagged, zero_division=0)),
        "false_alarms": int((flagged & (y == 0)).sum()),
        "missed": int((~flagged & (y == 1)).sum()),
    }


def main():
    kaggle_train, _ = split(load_kaggle())
    synthetic = load_messages(SYNTHETIC_CSV)[["text", "label"]]
    mine = load_messages(MY_CSV)
    if len(mine):
        synthetic = pd.concat([synthetic, mine[["text", "label"]]], ignore_index=True)
    dev, test = split_real(load_messages(REAL_CSV))
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(dev, dev["label"], dev["group"]))

    jobs, keys = [], []
    for r, (name, _, syn, use_real, share) in enumerate(ROUNDS):
        if not use_real:
            jobs.append(delayed(train_round)(kaggle_train, synthetic, dev.iloc[:0], syn, share))
            keys.append((r, None))
            continue
        for k, (fit_rows, _) in enumerate(folds):
            jobs.append(delayed(train_round)(kaggle_train, synthetic, dev.iloc[fit_rows], syn, share))
            keys.append((r, k))
    models = Parallel(n_jobs=4)(jobs)

    y = dev["label"].to_numpy()
    results = {"dev_messages": len(dev), "dev_scams": int(y.sum()),
               "test_messages": len(test), "test_scams": int(test["label"].sum()), "rounds": []}
    is_email = (dev["channel"] == "email").to_numpy()
    shipped_threshold = 0.44  # the old model's "be careful" line, so rounds are compared at one line
    for r, (name, change, *_rest) in enumerate(ROUNDS):
        oof = np.zeros(len(dev))
        polite = []
        for (rr, k), model in zip(keys, models):
            if rr != r:
                continue
            if k is None:
                oof = model.predict_proba(dev[["text"]])[:, 1]
            else:
                held = folds[k][1]
                oof[held] = model.predict_proba(dev.iloc[held][["text"]])[:, 1]
            polite.append(model.predict_proba(pd.DataFrame({"text": [POLITE]}))[0, 1])
        results["rounds"].append({
            "name": name, "change": change,
            "pr_auc": float(average_precision_score(y, oof)),
            **at(y, oof, shipped_threshold),
            "polite_score": round(100 * float(np.mean(polite))),
            # Genuine notices and WhatsApp scams look different whatever they say.
            # Emails are the one kind on both sides, so this is the fairer test.
            "email_pr_auc": float(average_precision_score(y[is_email], oof[is_email])),
        })

    # --- The one and only look at the locked test part ---
    yt, email_t = test["label"].to_numpy(), (test["channel"] == "email").to_numpy()
    saved = joblib.load(MODEL_PATH)  # thresholds of the model that ships, from python -m detector.train
    final = {}
    for name, label in (("Round 0", "before"), (SHIPS, "after")):
        _, _, syn, use_real, share = next(r for r in ROUNDS if r[0] == name)
        model = train_round(kaggle_train, synthetic, dev if use_real else dev.iloc[:0], syn, share)
        scores = model.predict_proba(test[["text"]])[:, 1]
        final[label] = {
            "round": name, "pr_auc": float(average_precision_score(yt, scores)),
            "email_pr_auc": float(average_precision_score(yt[email_t], scores[email_t])) if email_t.any() else None,
            **{level: at(yt, scores, saved["thresholds"][level] if label == "after" else old)
               for level, old in (("caution", 0.44), ("danger", 0.79))},
        }
    results["test"] = final
    results["test_emails"] = int(email_t.sum())
    (ROOT / "reports/rounds.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
