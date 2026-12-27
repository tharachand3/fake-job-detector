"""Score one message and say why."""
import re
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from detector.features import CLUE_LABELS, find_clues
from detector.train import MODEL_PATH

_PLACEHOLDERS = {
    "emailaddress": "Includes an email address",
    "weblink": "Includes a web link",
    "phonenumber": "Includes a phone number",
}


class NotEnoughText(ValueError):
    """The message has too few words to judge."""


@lru_cache
def load_model():
    return joblib.load(MODEL_PATH)


@lru_cache
def feature_names():
    """All 30,000 of them. Building the list took most of the time of a check, and it never changes."""
    return load_model()["model"].named_steps["features"].get_feature_names_out()


def find_in_message(feature: str, text: str) -> str | None:
    """The words of `feature` as the sender wrote them, including the small words in between."""
    between = r"\W+(?:\w+\W+){0,4}?"
    match = re.search(rf"\b{between.join(feature.split())}\b", text, re.IGNORECASE)
    return match.group() if match else None


def explain(text: str, top: int = 3) -> dict:
    """Return the score, the risk level and the reasons that moved the score most.

    Logistic regression adds up (weight x feature value) for every feature, then
    squashes the sum to 0..1. So each product IS that feature's share of the
    decision, and the reasons are simply the largest products.
    """
    if len(re.findall(r"[a-z]{2,}", text.lower())) < 5:
        raise NotEnoughText
    saved = load_model()
    features, classifier = saved["model"].named_steps.values()
    row = features.transform(pd.DataFrame({"text": [text]}))
    row = np.asarray(row.todense()).ravel() if hasattr(row, "todense") else row.ravel()
    columns = row.nonzero()[0]
    if len(columns) == 0:  # five words, but none the model has ever seen
        raise NotEnoughText
    score = float(classifier.predict_proba([row])[0, 1])
    level = next((lv for lv in ("danger", "caution") if score >= saved["thresholds"][lv]), "low")

    names = feature_names()
    pushes = [(float(classifier.coef_[0, c] * row[c]), names[c]) for c in columns]
    # A flagged message is explained by what raised the score, a clear one by what lowered it.
    direction = -1 if level == "low" else 1
    pushes = sorted((p for p in pushes if p[0] * direction > 0), key=lambda p: -abs(p[0]))

    clues = find_clues(text)
    reasons, used = [], set()
    for push, name in pushes:
        kind, _, feature = name.partition("__")
        words = feature.split()
        placeholder = next((_PLACEHOLDERS[w] for w in words if w in _PLACEHOLDERS), None)
        if kind == "clues" and level == "low":
            continue  # a warning sign is never a reason to trust a message; it is listed in also_spotted
        if kind == "clues":
            title, quote = CLUE_LABELS[feature], clues[feature]
        elif used & set(words):
            continue  # "registration" adds nothing after "registration fee"
        elif placeholder:
            title, quote = placeholder, None
        else:
            title = "Common in scam posts" if push > 0 else "Common in real posts"
            quote = find_in_message(feature, text)
        used |= {*words, *(quote or "").lower().split()}
        reasons.append(
            {"kind": "clue" if kind == "clues" else "word", "title": title, "quote": quote, "push": round(push, 3)}
        )
        if len(reasons) == top:
            break

    shown = {r["title"] for r in reasons}
    also = [
        {"kind": "clue", "title": CLUE_LABELS[c], "quote": quote}
        for c, quote in clues.items()
        if CLUE_LABELS[c] not in shown
    ]
    return {
        "score": round(score * 100),
        "level": level,
        "reasons": reasons,
        "also_spotted": also,
        "not_found": [label for clue, label in CLUE_LABELS.items() if clue not in clues],
    }
