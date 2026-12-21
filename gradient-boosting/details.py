"""Lab 12, the small details shown on screen: the four example neighborhoods, the three questions inside the tiny tree, how deep the giant tree goes, and the over-trusted model on its own homework."""
import numpy as np
from sklearn.datasets import fetch_california_housing
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor
d = fetch_california_housing(); X, y = d.data, d.target; names = list(d.feature_names)
Xa, Xb, ya, yb = train_test_split(X, y, test_size=0.25, random_state=12)
rmse = lambda p, t: float(np.sqrt(np.mean((p - t) ** 2)))
mean = float(ya.mean()); left = ya - mean
pick = lambda target: int(np.argmin(np.abs(left - target)))
usd = lambda v: f"${round(v * 100000 / 100) * 100:,}"
print("average price in the training data:", usd(mean))
print("four example neighborhoods (price, what the average guess leaves over):")
for i in (pick(0.8), pick(-0.3), 0, 1): print(f"  row {i:5d}: price {usd(ya[i])} | income ${round(Xa[i, 0] * 10000 / 100) * 100:,} | left over {'+' if left[i] > 0 else '-'}{usd(abs(left[i]))}")
t2 = DecisionTreeRegressor(max_depth=2, random_state=0).fit(Xa, ya).tree_
print("inside the tiny tree (3 questions, 4 leaves):")
for k in range(t2.node_count):
    if t2.feature[k] >= 0: print(f"  question: is {names[t2.feature[k]]} <= {t2.threshold[k]:.2f}?  ({t2.n_node_samples[k]:,} neighborhoods reach it)")
    else: print(f"  leaf: answer {usd(t2.value[k][0][0])}  ({t2.n_node_samples[k]:,} neighborhoods)")
def boost(n, rate, depth):
    pa, pb, hist = np.full_like(ya, mean), np.full_like(yb, mean), []
    for i in range(n):
        t = DecisionTreeRegressor(max_depth=depth, random_state=i).fit(Xa, ya - pa); pa += rate * t.predict(Xa); pb += rate * t.predict(Xb); hist.append((rmse(pa, ya), rmse(pb, yb)))
    return np.array(hist)
h1 = boost(1000, 1.0, 6)
big = DecisionTreeRegressor(random_state=0).fit(Xa, ya)
print("giant tree: the longest path asks", big.get_depth(), "questions")
print("depth 6, rate 1.0, error on the hidden neighborhoods by number of trees:", " | ".join(f"after {n:,}: {usd(h1[n - 1, 1])}" for n in (1, 6, 10, 100, 1000)), "| best at", int(h1[:, 1].argmin()) + 1, "trees")
print("depth 6, rate 1.0, error on its own homework after 1,000 trees:", f"${h1[999, 0] * 100000:,.0f}")
