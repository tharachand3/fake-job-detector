# Results

Written by `python -m detector.train`. Precision and recall are for the fake class.

## Experiments (5-fold cross-validation on the train set)

| What changed | Accuracy | Precision | Recall | Caught | Missed | False alarms |
|---|---|---|---|---|---|---|
| Always say “real” | 95.2% | 0.0% | 0.0% | 0 | 693 | 0 |
| Words only (TF-IDF + logistic regression) | 96.6% | 99.0% | 29.9% | 207 | 486 | 2 |
| + class_weight=balanced | 97.5% | 72.9% | 76.0% | 527 | 166 | 196 |
| + threshold tuned for recall | 95.3% | 51.0% | 88.2% | 611 | 82 | 586 |
| + 9 hand-written clues | 97.1% | 67.7% | 78.6% | 545 | 148 | 260 |
| + India messages (this one ships) | 96.7% | 62.8% | 79.2% | 549 | 144 | 325 |

PR-AUC judges the ranking of scores without any threshold, so it shows whether a change to the model helped:

| Model | PR-AUC |
|---|---|
| Always say “real” | 0.048 |
| Words only (TF-IDF + logistic regression) | 0.810 |
| + class_weight=balanced | 0.834 |
| + 9 hand-written clues | 0.819 |
| + India messages (this one ships) | 0.813 |

## Test set, never used to choose anything (3576 postings, 173 fake)

| Level | Accuracy | Precision | Recall | Caught | Missed | False alarms |
|---|---|---|---|---|---|---|
| Caution (score ≥ 0.46) | 97.1% | 65.0% | 85.0% | 147 | 26 | 79 |
| Danger (score ≥ 0.79) | 97.7% | 91.0% | 58.4% | 101 | 72 | 10 |

## Synthetic India messages (80, 40 scams)

| Model | Accuracy | Precision | Recall | Caught | Missed | False alarms |
|---|---|---|---|---|---|---|
| Before: Kaggle only | 57.5% | 80.0% | 20.0% | 8 | 32 | 2 |
| After: cross-validated | 71.2% | 74.3% | 65.0% | 26 | 14 | 9 |

| Model | PR-AUC |
|---|---|
| Kaggle only | 0.706 |
| With India messages, words only | 0.711 |
| With India messages, words + clues | 0.805 |

## Real messages from public pages, dev part (79, 39 scams)

| Model | Accuracy | Precision | Recall | Caught | Missed | False alarms |
|---|---|---|---|---|---|---|
| Before: Kaggle only | 54.4% | 63.6% | 17.9% | 7 | 32 | 4 |
| After: cross-validated | 86.1% | 91.2% | 79.5% | 31 | 8 | 3 |

| Model | PR-AUC |
|---|---|
| Kaggle only | 0.676 |
| With India messages, words only | 0.953 |
| With India messages, words + clues | 0.951 |
