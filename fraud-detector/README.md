# Runtime Lab #4 · This AI is 99.83% accurate. It catches zero fraud.

One file that builds a useless fraud detector, then a working one, then shows why the score everybody quotes cannot tell them apart.

## The five ideas, and where each one lives in `fraud_lab.py`

| Idea | In plain words | In the code |
|---|---|---|
| 1. Class imbalance, and the baseline | Fraud is 1 payment in 579. A model that says "not fraud" to everything is 99.83% accurate | `"lazy model, all data"` |
| 2. The confusion matrix | Four boxes instead of one score: caught, missed, false alarm, left alone | `boxes()` |
| 3. Precision and recall | Of my alarms, how many were real. Of the real frauds, how many I caught | `boxes()` |
| 4. The threshold | The model gives a score from 0 to 1. You choose the line. Moving it trades missed frauds for false alarms | `"moving the line"` |
| 5. Cost | Put the line where the mistakes cost least, and say your assumptions out loud | `money()`, `"cost"` |

## Get the data

The dataset is the public "Credit Card Fraud Detection" set (284,807 card payments by European cardholders over two days in September 2013, 492 of them fraud; the feature columns are anonymised). It is not included here. Download `creditcard.csv` from Kaggle (search for "Credit Card Fraud Detection", published by the Machine Learning Group of ULB) and put it next to `fraud_lab.py`.

## Run it

```
pip install scikit-learn pandas
python fraud_lab.py
```

About two minutes. It prints every number used in the video and writes them to `logs/results.json`.

## What you should see

| | Caught | False alarms | Accuracy |
|---|---|---|---|
| Says "not fraud" to everything (all 284,807 payments) | 0 of 492 | 0 | 99.83% |
| The same lazy model on the test days | 0 of 75 | 0 | 99.87% |
| Logistic regression, line at 0.5 | 42 of 75 | 14 | 99.92% |
| Same model, line at 0.02 | 62 of 75 | 206 | 99.62% (lower than doing nothing) |
| Same model, line at 0.0001 | 75 of 75 | 49,906 | 12.4% |

Cost on the test days, if a missed fraud costs the amount stolen and a check costs 5: lazy model 7,729 · line at 0.5: 5,239 · cheapest line (0.14, chosen on a separate slice): 3,170.

## How the test is kept honest

- The payments are in time order. The model learns from the first 60%, the next 20% is kept aside to choose the line, and everything reported comes from the last 20% (56,962 payments, 75 fraud).
- The line is never tuned on the test payments.

## Honest notes

- **"5 per check" is an assumption**, not a real figure. Change `check` and the best line moves: at 1 per check it drops to about 0.01 and catches 65 of 75.
- **The amounts have no currency in the file.** We treat them as plain numbers.
- **This is the simplest model on purpose.** The lesson is the measuring, not the model. Real fraud systems use much more, and fraud changes over time.
- **One dataset, two days.** With only 75 frauds in the test, a few payments either way move the percentages a lot.
- **Counting frauds is not counting money.** With the line at 0.001 the model misses only 3 of 75 frauds, and those 3 are a quarter of the money.

## Your turn

Change what a check costs to 50. Watch where the line goes, and ask what kind of company that would be.
