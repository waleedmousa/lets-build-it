"""Lab 12, the parts written by hand: one question found by hand, the boosting loop with hand-made trees, and the question a tree cannot answer."""
import numpy as np
from sklearn.datasets import fetch_california_housing
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor
d = fetch_california_housing(); X, y = d.data, d.target; names = list(d.feature_names)
Xa, Xb, ya, yb = train_test_split(X, y, test_size=0.25, random_state=12)
rmse = lambda p, t: float(np.sqrt(np.mean((p - t) ** 2)))
print("features:", names, "| train", len(Xa), "test", len(Xb), "| average value", round(float(ya.mean()), 3))
# 1. one question, found by hand: try every feature and many thresholds, keep the split that leaves the smallest error
def best_question(X, r):
    best = (1e18, None, None)
    for j in range(X.shape[1]):
        for thr in np.quantile(X[:, j], np.linspace(0.02, 0.98, 97)):
            left = X[:, j] <= thr
            if left.sum() < 20 or (~left).sum() < 20: continue
            err = ((r[left] - r[left].mean()) ** 2).sum() + ((r[~left] - r[~left].mean()) ** 2).sum()
            if err < best[0]: best = (err, j, float(thr))
    _, j, thr = best; left = X[:, j] <= thr
    return j, thr, float(r[left].mean()), float(r[~left].mean())
j, thr, lo, hi = best_question(Xa, ya)
print(f"hand-made one-question tree: is {names[j]} <= {thr:.2f}? yes -> {lo:.3f}, no -> {hi:.3f} | test error {rmse(np.where(Xb[:, j] <= thr, lo, hi), yb):.3f}")
sk = DecisionTreeRegressor(max_depth=1, random_state=0).fit(Xa, ya); print("sklearn one-question tree: feature", names[sk.tree_.feature[0]], "threshold", round(float(sk.tree_.threshold[0]), 2), "| test error", round(rmse(sk.predict(Xb), yb), 3))
# 2. boosting with hand-made one-question trees only (no sklearn inside the loop)
pa, pb = np.full_like(ya, ya.mean()), np.full_like(yb, ya.mean()); asked = []
for i in range(1, 51):
    j, thr, lo, hi = best_question(Xa, ya - pa); asked.append(names[j])
    pa += 0.3 * np.where(Xa[:, j] <= thr, lo, hi); pb += 0.3 * np.where(Xb[:, j] <= thr, lo, hi)
    if i in (1, 10, 50): print(f"{i:3d} hand-made one-question trees, rate 0.3: test error {rmse(pb, yb):.3f}")
print("first five questions asked:", asked[:5])
# 3. the question a tree cannot answer: a district richer than anything it has seen
pred_a = np.full_like(ya, ya.mean()); trees = []
for i in range(300):
    t = DecisionTreeRegressor(max_depth=2, random_state=i).fit(Xa, ya - pred_a); pred_a += 0.3 * t.predict(Xa); trees.append(t)
predict = lambda Z: ya.mean() + 0.3 * sum(t.predict(Z) for t in trees)
row = np.median(Xa, axis=0); inc = names.index("MedInc"); print("highest income in the training data:", round(float(Xa[:, inc].max()), 2), "| median district income:", round(float(row[inc]), 2))
for v in (2, 5, 10, 15, 20, 50, 100):
    z = row.copy(); z[inc] = v; print(f"  median district but income = {v:>3} (x$10,000): predicted value {float(predict(z[None])[0]):.3f}")
