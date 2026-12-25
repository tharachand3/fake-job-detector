"""Run every experiment, train the final model, and test it.

    python -m detector.train

Everything is compared with cross-validation on the TRAIN set. The test set is
scored at the very end, for the model that ships, and no choice depends on it.
"""
import json

import joblib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, average_precision_score, confusion_matrix, precision_recall_curve, precision_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.utils.class_weight import compute_sample_weight

from detector.data import MY_CSV, REAL_CSV, ROOT, SEED, SYNTHETIC_CSV, load_kaggle, load_messages, split, split_real
from detector.features import CLUE_NAMES, build_model

MODEL_PATH = ROOT / "models/model.joblib"
INDIA_SHARE = 0.35  # India messages get this much of the total weight, however few there are (detector/rounds.py)


def weights(n_kaggle_labels, india_labels, share=INDIA_SHARE):
    """Balance scam and real inside each source, then give India a fixed share.

    Without this, 80 messages would be drowned out by 14,000 US postings.
    """
    kaggle = compute_sample_weight("balanced", n_kaggle_labels)
    if len(india_labels) == 0:
        return kaggle
    india = compute_sample_weight("balanced", india_labels)
    india *= share / (1 - share) * kaggle.sum() / india.sum()
    return np.concatenate([kaggle, india])


def fit(model, kaggle, india=None, share=INDIA_SHARE):
    """Fit on Kaggle rows, plus India messages when given."""
    if india is None or india.empty:
        return clone(model).fit(kaggle[["text"]], kaggle["label"])
    rows = pd.concat([kaggle[["text", "label"]], india[["text", "label"]]], ignore_index=True)
    w = weights(kaggle["label"], india["label"], share)
    return clone(model).fit(rows[["text"]], rows["label"], classifier__sample_weight=w)


def metrics(y, flagged):
    tn, fp, fn, tp = confusion_matrix(y, flagged, labels=[0, 1]).ravel()
    return {
        "accuracy": float(accuracy_score(y, flagged)),
        "precision": float(precision_score(y, flagged, zero_division=0)),
        "recall": float(recall_score(y, flagged, zero_division=0)),
        "caught": int(tp), "missed": int(fn), "false_alarms": int(fp), "correctly_cleared": int(tn),
    }


def pick_thresholds(y, scores):
    """caution: best F2, which counts recall more, because a missed scam costs a
    student money while a false alarm costs a minute of checking.
    danger: the lowest score at which at least 90% of flagged posts are fake."""
    precision, recall, cut = precision_recall_curve(y, scores)
    precision, recall = precision[:-1], recall[:-1]
    f2 = 5 * precision * recall / np.maximum(4 * precision + recall, 1e-9)
    caution = float(cut[np.argmax(f2)])
    danger = float(cut[np.argmax(precision >= 0.90)])
    return {"caution": caution, "danger": max(danger, caution)}


def main():
    train, test = split(load_kaggle())
    synthetic, mine = load_messages(SYNTHETIC_CSV), load_messages(MY_CSV)
    real_dev, _ = split_real(load_messages(REAL_CSV))  # the locked test part is only scored in detector/rounds.py
    india = pd.concat([synthetic[["text", "label"]], mine[["text", "label"]], real_dev[["text", "label"]]], ignore_index=True)
    india["label"] = india["label"].astype(int)

    # --- Experiments: cross-validated, one change at a time ---
    plain, balanced = build_model(), build_model(class_weight="balanced")
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(train, train["label"], train["group"]))
    india_folds = list(StratifiedKFold(5, shuffle=True, random_state=SEED).split(india, india["label"]))

    def score_kaggle_only(fit_rows, held_out):
        """Three experiments share one vectoriser, because vectorising is the slow part."""
        features = clone(plain.named_steps["features"])
        x = features.fit_transform(train.iloc[fit_rows][["text"]]).tocsr()
        x_out = features.transform(train.iloc[held_out][["text"]]).tocsr()
        y = train["label"].iloc[fit_rows]
        n_words = x.shape[1] - len(CLUE_NAMES)  # the clue columns come last
        scores = {}
        for name, model, n in [("words", plain, n_words), ("balanced", balanced, n_words), ("clues", balanced, x.shape[1])]:
            classifier = clone(model.named_steps["classifier"]).fit(x[:, :n], y)
            scores[name] = classifier.predict_proba(x_out[:, :n])[:, 1]
        return scores

    def score_with_india(fit_rows, held_out):
        fitted = fit(plain, train.iloc[fit_rows], india)
        return {"india": fitted.predict_proba(train.iloc[held_out][["text"]])[:, 1]}

    def score_india_messages(fit_rows, held_out):
        """Score unseen India messages with the clues, and again without them."""
        rows = pd.concat([train[["text", "label"]], india.iloc[fit_rows]], ignore_index=True)
        w = weights(train["label"], india["label"].iloc[fit_rows])
        features = clone(plain.named_steps["features"])
        x = features.fit_transform(rows[["text"]]).tocsr()
        x_out = features.transform(india.iloc[held_out][["text"]]).tocsr()
        both = []
        for n in (x.shape[1], x.shape[1] - len(CLUE_NAMES)):
            classifier = clone(plain.named_steps["classifier"]).fit(x[:, :n], rows["label"], sample_weight=w)
            both.append(classifier.predict_proba(x_out[:, :n])[:, 1])
        return both

    jobs = [delayed(score_kaggle_only)(a, b) for a, b in folds]
    jobs += [delayed(score_with_india)(a, b) for a, b in folds]
    jobs += [delayed(score_india_messages)(a, b) for a, b in india_folds]
    jobs += [delayed(fit)(balanced, train), delayed(fit)(plain, train, india)]
    *done, before_model, final = Parallel(n_jobs=4)(jobs)

    # Put each held-out fold's scores back in the original row order.
    oof = {name: np.zeros(len(train)) for name in ("words", "balanced", "clues", "india")}
    for (_, held_out), scores in zip(folds + folds, done[:10]):
        for name, values in scores.items():
            oof[name][held_out] = values
    india_after, india_no_clues = np.zeros(len(india)), np.zeros(len(india))
    for (_, held_out), values in zip(india_folds, done[10:]):
        india_after[held_out], india_no_clues[held_out] = values
    india_before = before_model.predict_proba(india[["text"]])[:, 1]

    y = train["label"].to_numpy()
    dummy = DummyClassifier(strategy="most_frequent").fit(train[["text"]], y).predict(train[["text"]])
    cut = pick_thresholds(y, oof["india"])
    tuned = {name: pick_thresholds(y, scores)["caution"] for name, scores in oof.items()}
    experiments = [
        {"name": "Always say “real”", "pr_auc": float(y.mean()), **metrics(y, dummy)},
        *(
            {"name": label, "pr_auc": float(average_precision_score(y, oof[key])), **metrics(y, oof[key] >= at)}
            for label, key, at in [
                ("Words only (TF-IDF + logistic regression)", "words", 0.5),
                ("+ class_weight=balanced", "balanced", 0.5),
                ("+ threshold tuned for recall", "balanced", tuned["balanced"]),
                (f"+ {len(CLUE_NAMES)} hand-written clues", "clues", tuned["clues"]),
                ("+ India messages (this one ships)", "india", tuned["india"]),
            ]
        ),
    ]

    # --- The one and only look at the test set ---
    test_scores = final.predict_proba(test[["text"]])[:, 1]
    row = np.arange(len(india))
    is_synthetic = row < len(synthetic)
    is_mine = (row >= len(synthetic)) & (row < len(synthetic) + len(mine))
    is_real = row >= len(synthetic) + len(mine)
    yi = india["label"].to_numpy()

    def before_after(rows):
        if not rows.any():
            return None
        return {
            "messages": int(rows.sum()),
            "scams": int(yi[rows].sum()),
            "pr_auc": {
                "Kaggle only": float(average_precision_score(yi[rows], india_before[rows])),
                "With India messages, words only": float(average_precision_score(yi[rows], india_no_clues[rows])),
                "With India messages, words + clues": float(average_precision_score(yi[rows], india_after[rows])),
            },
            "before": metrics(yi[rows], india_before[rows] >= tuned["clues"]),
            "after": metrics(yi[rows], india_after[rows] >= cut["caution"]),
        }

    results = {
        "data": {
            "train_rows": len(train), "train_fakes": int(y.sum()),
            "test_rows": len(test), "test_fakes": int(test["label"].sum()),
        },
        "thresholds": cut,
        "experiments": experiments,
        "test": {k: metrics(test["label"], test_scores >= v) for k, v in cut.items()},
        "india_synthetic": before_after(is_synthetic),
        "india_mine": before_after(is_mine),
        "india_real_dev": before_after(is_real),
    }
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump({"model": final, "thresholds": cut}, MODEL_PATH, compress=3)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "reports/results.md").write_text(to_markdown(results), encoding="utf-8")
    print(to_markdown(results))


def to_markdown(r):
    def row(name, m):
        return (f"| {name} | {m['accuracy']:.1%} | {m['precision']:.1%} | {m['recall']:.1%} "
                f"| {m['caught']} | {m['missed']} | {m['false_alarms']} |")

    head = "| {} | Accuracy | Precision | Recall | Caught | Missed | False alarms |\n|---|---|---|---|---|---|---|"
    out = ["# Results", "", "Written by `python -m detector.train`. Precision and recall are for the fake class.", "",
           "## Experiments (5-fold cross-validation on the train set)", "", head.format("What changed")]
    out += [row(e["name"], e) for e in r["experiments"]]
    out += ["", "PR-AUC judges the ranking of scores without any threshold, so it shows whether a change to the "
            "model helped:", "", "| Model | PR-AUC |", "|---|---|"]
    out += [f"| {e['name']} | {e['pr_auc']:.3f} |" for e in r["experiments"] if "threshold" not in e["name"]]
    out += ["", f"## Test set, never used to choose anything ({r['data']['test_rows']} postings, {r['data']['test_fakes']} fake)", "",
            head.format("Level")]
    out += [row(f"{k.title()} (score ≥ {r['thresholds'][k]:.2f})", m) for k, m in r["test"].items()]
    for key, title in (("india_synthetic", "Synthetic India messages"), ("india_mine", "My own messages"),
                       ("india_real_dev", "Real messages from public pages, dev part")):
        if r.get(key):
            d = r[key]
            out += ["", f"## {title} ({d['messages']}, {d['scams']} scams)", "", head.format("Model"),
                    row("Before: Kaggle only", d["before"]), row("After: cross-validated", d["after"]),
                    "", "| Model | PR-AUC |", "|---|---|"]
            out += [f"| {name} | {value:.3f} |" for name, value in d["pr_auc"].items()]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
