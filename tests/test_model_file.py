"""The saved model, the pinned packages and the reports must belong together."""
import json

import sklearn

from detector.data import ROOT
from detector.explain import load_model


def test_the_model_was_saved_by_the_pinned_scikit_learn():
    pins = (ROOT / "requirements.txt").read_text()
    made_with = load_model()["model"].__getstate__()["_sklearn_version"]
    assert f"scikit-learn=={sklearn.__version__}" in pins
    assert made_with == sklearn.__version__


def test_the_reports_describe_this_model():
    results = json.loads((ROOT / "reports/results.json").read_text(encoding="utf-8"))
    assert load_model()["thresholds"] == results["thresholds"]
