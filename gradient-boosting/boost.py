"""Lab 12: gradient boosting written by hand. Every tiny tree is trained on what the team so far still gets wrong."""
import numpy as np
from sklearn.datasets import fetch_california_housing
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor
d = fetch_california_housing(); X, y = d.data, d.target                      # 20,640 districts; y = median house value in $100,000s
Xa, Xb, ya, yb = train_test_split(X, y, test_size=0.25, random_state=12)
rmse = lambda p, t: float(np.sqrt(np.mean((p - t) ** 2)))
print("rows", len(X), "train", len(Xa), "test", len(Xb))
print("guess the average every time:", round(rmse(np.full_like(yb, ya.mean()), yb), 3))
one = DecisionTreeRegressor(max_depth=2, random_state=0).fit(Xa, ya); print("one tiny tree (4 leaves):", round(rmse(one.predict(Xb), yb), 3))
big = DecisionTreeRegressor(random_state=0).fit(Xa, ya); print("one giant tree:", big.get_n_leaves(), "leaves | train", round(rmse(big.predict(Xa), ya), 3), "| test", round(rmse(big.predict(Xb), yb), 3))
def boost(n, rate, depth=2):
    pred_a, pred_b, hist = np.full_like(ya, ya.mean()), np.full_like(yb, ya.mean()), []
    for i in range(n):
        t = DecisionTreeRegressor(max_depth=depth, random_state=i).fit(Xa, ya - pred_a)   # fit the leftovers
        pred_a += rate * t.predict(Xa); pred_b += rate * t.predict(Xb); hist.append((rmse(pred_a, ya), rmse(pred_b, yb)))
    return hist
h = boost(1000, 0.3)
for n in (1, 2, 5, 10, 50, 100, 300, 1000): print(f"{n:5d} tiny trees, rate 0.3: train {h[n-1][0]:.3f} | test {h[n-1][1]:.3f}")
best = int(np.argmin([b for _, b in h])) + 1; print("best test error at", best, "trees:", round(h[best-1][1], 3))
h1 = boost(1000, 1.0, depth=6)
for n in (1, 10, 100, 1000): print(f"{n:5d} deep trees (depth 6), rate 1.0: train {h1[n-1][0]:.3f} | test {h1[n-1][1]:.3f}")
b1 = int(np.argmin([b for _, b in h1])) + 1; print("deep + rate 1.0: best test at", b1, "trees:", round(h1[b1-1][1], 3))
