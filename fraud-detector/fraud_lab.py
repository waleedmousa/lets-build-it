"""Runtime Lab #4 - "99.83% accurate. Catches zero fraud."
Data: the public credit card fraud dataset (284,807 card payments over two days, 492 of them fraud).
Run:  python fraud_lab.py      (about two minutes on a laptop)
"""
import json, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

df = pd.read_csv("creditcard.csv").sort_values("Time").reset_index(drop=True)
y = df["Class"].values; X = df.drop(columns=["Class"]).values; amount = df["Amount"].values
LOG = {"data": dict(payments=len(df), fraud=int(y.sum()), fraud_percent=round(100 * y.mean(), 3), one_in=round(1 / y.mean()),
                    hours=round(df["Time"].max() / 3600, 1), fraud_amount_total=round(float(amount[y == 1].sum()), 2),
                    fraud_amount_median=float(np.median(amount[y == 1])), normal_amount_median=float(np.median(amount[y == 0])))}

def boxes(y, flag):                                   # the four boxes (the confusion matrix)
    tp = int(((flag == 1) & (y == 1)).sum()); fp = int(((flag == 1) & (y == 0)).sum())
    fn = int(((flag == 0) & (y == 1)).sum()); tn = int(((flag == 0) & (y == 0)).sum())
    return dict(caught=tp, false_alarms=fp, missed=fn, correctly_left_alone=tn,
                accuracy=round(100 * (tp + tn) / len(y), 3),
                recall=round(100 * tp / max(tp + fn, 1), 1),            # of all the fraud, how much did we catch?
                precision=round(100 * tp / max(tp + fp, 1), 1))          # of everything we flagged, how much was fraud?

# IDEA 1: the lazy model. It says "not fraud" to everything. No training needed, so score it on all the data.
LOG["lazy model, all data"] = boxes(y, np.zeros(len(y), int))

# An honest test: learn from the first 60% of the two days, tune on the next 20%, test on the last 20%.
a, b = int(0.6 * len(df)), int(0.8 * len(df))
Xtr, ytr, Xva, yva, Xte, yte, amt = X[:a], y[:a], X[a:b], y[a:b], X[b:], y[b:], amount[b:]
LOG["split"] = dict(train=a, tune=b - a, test=len(yte), fraud_train=int(ytr.sum()), fraud_tune=int(yva.sum()), fraud_test=int(yte.sum()),
                    test_fraud_amount=round(float(amt[yte == 1].sum()), 2))
LOG["lazy model, test"] = boxes(yte, np.zeros(len(yte), int))

# IDEA 2: a real model, the plainest one. It gives every payment a score from 0 to 1.
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(Xtr, ytr)
va, te = model.predict_proba(Xva)[:, 1], model.predict_proba(Xte)[:, 1]
LOG["real model, line at 50%"] = boxes(yte, (te >= 0.5).astype(int))
LOG["flag everything"] = boxes(yte, np.ones(len(yte), int))

# IDEA 4: the threshold. Same model, same scores. Only the line moves.
LOG["moving the line"] = {str(t): boxes(yte, (te >= t).astype(int)) for t in (0.9, 0.5, 0.1, 0.02, 0.01, 0.001, 0.0001)}
LOG["sweep"] = [dict(line=float(t), **{k: v for k, v in boxes(yte, (te >= t).astype(int)).items() if k in ("caught", "false_alarms", "missed", "accuracy", "recall", "precision")})
                for t in np.unique(np.round(np.concatenate([np.logspace(-6, -0.001, 60), [0.5]]), 6))]

# IDEA 5: cost. A missed fraud costs the amount stolen (real, from the data).
# A false alarm costs CHECK (an assumption: someone, or something, has to check that payment).
def money(flag, check):
    return round(float(amt[(flag == 0) & (yte == 1)].sum()) + check * int(flag.sum()), 2)
LOG["cost"] = {}
for check in (1, 5, 25):
    grid = np.unique(np.round(np.logspace(-6, -0.001, 400), 7))
    tune = [float(amount[a:b][(va < t) & (yva == 1)].sum()) + check * int((va >= t).sum()) for t in grid]
    t = float(grid[int(np.argmin(tune))])                               # line chosen on the tuning days, never on the test days
    LOG["cost"][f"check costs {check}"] = dict(line_chosen_on_tuning_days=t, **boxes(yte, (te >= t).astype(int)),
        cost_at_that_line=money((te >= t).astype(int), check), cost_at_50=money((te >= 0.5).astype(int), check),
        cost_of_lazy_model=money(np.zeros(len(yte), int), check), cost_of_flag_everything=money(np.ones(len(yte), int), check))
LOG["score histogram"] = dict(edges=[0, 1e-5, 1e-4, 1e-3, 1e-2, 0.1, 0.5, 0.9, 1.0001],
    normal=np.histogram(te[yte == 0], [0, 1e-5, 1e-4, 1e-3, 1e-2, 0.1, 0.5, 0.9, 1.0001])[0].tolist(),
    fraud=np.histogram(te[yte == 1], [0, 1e-5, 1e-4, 1e-3, 1e-2, 0.1, 0.5, 0.9, 1.0001])[0].tolist())
low = (te < 0.001) & (yte == 1)                     # the frauds the model could not see even with the line at 1 in 1,000
LOG["missed at a line of 0.001"] = dict(count=int(low.sum()), amounts=sorted(float(x) for x in amt[low]), total=round(float(amt[low].sum()), 2),
                                        share_of_test_fraud_money=round(100 * float(amt[low].sum()) / float(amt[yte == 1].sum()), 1))
# data for the pictures in the video: where every test payment's score sits, and what each line position would do
grid = np.logspace(-5, 0, 251)
LOG["picture"] = dict(lines=[float(g) for g in grid], caught=[int(((te >= g) & (yte == 1)).sum()) for g in grid],
                      false_alarms=[int(((te >= g) & (yte == 0)).sum()) for g in grid],
                      cost_if_check_is_5=[money((te >= g).astype(int), 5) for g in grid],
                      fraud_scores=[float(x) for x in te[yte == 1]], fraud_amounts=[float(x) for x in amt[yte == 1]],
                      normal_hist=np.histogram(np.log10(np.clip(te[yte == 0], 1e-5, 1)), bins=50, range=(-5, 0))[0].tolist())
json.dump(LOG, open("logs/results.json", "w"), indent=1)
print(json.dumps({k: v for k, v in LOG.items() if k != "sweep"}, indent=1))
