import pandas as pd
import pytest

from detector.data import SYNTHETIC_CSV, load_messages
from detector import explain as explain_module
from detector.explain import explain, find_in_message


def test_every_quote_is_word_for_word_in_the_message():
    for text in load_messages(SYNTHETIC_CSV)["text"]:
        result = explain(text)
        for sign in result["reasons"] + result["also_spotted"]:
            assert sign["quote"] is None or sign["quote"] in text


@pytest.mark.parametrize(
    "feature,quote",
    [
        ("using link", "using the link"),  # the model skips words like "the"
        ("kindly", "Kindly"),
        ("entry job", None),  # both words are there, but not in this order
    ],
)
def test_quote_is_what_the_sender_wrote(feature, quote):
    assert find_in_message(feature, "Apply using the link. Kindly reply for this job in data entry.") == quote


@pytest.mark.parametrize("below_or_at,level", [("at danger", "danger"), ("below danger", "caution"), ("at caution", "caution"), ("below caution", "low")])
def test_a_score_on_the_line_gets_the_higher_level(monkeypatch, below_or_at, level):
    text = "Kindly send your resume for the customer service job in our office."
    saved = explain_module.load_model()
    score = float(saved["model"].predict_proba(pd.DataFrame({"text": [text]}))[0, 1])
    # Move the lines around this one score, instead of hunting for a message on each line.
    lines = {
        "at danger": {"danger": score, "caution": score / 2},
        "below danger": {"danger": score + 1e-9, "caution": score / 2},
        "at caution": {"danger": 1.0, "caution": score},
        "below caution": {"danger": 1.0, "caution": score + 1e-9},
    }[below_or_at]
    monkeypatch.setattr(explain_module, "load_model", lambda: {**saved, "thresholds": lines})
    assert explain(text)["level"] == level
