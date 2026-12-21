# Runtime Labs 12 · One giant tree lost to 100 tiny trees

Gradient boosting, built by hand. One job for every model: predict the price of a California neighborhood.
One giant decision tree memorizes 15,480 neighborhoods and still loses to 100 tiny trees that each ask only three questions.

Three files. `boost.py` is the code on screen (24 lines): the baselines, the giant tree and the boosting loop.
`by_hand.py` writes the tree itself by hand, with no library inside the loop, and asks the question a tree cannot answer.
`details.py` prints the small things you saw on screen: the example neighborhoods, the questions inside the tiny tree, how deep the giant goes.

## The whole idea in five lines

```text
def boost(n, rate, depth=2):
    pred = average price, for everyone
    for i in range(n):
        t = a tiny tree trained on (real price - pred)     # what is still wrong
        pred += rate * t.predict(...)                      # trust it only a little
```

"Boosting": each new tree is added to the team. "Gradient": each one aims at what is left, the direction that shrinks the error fastest.

## Run it (2 to 3 minutes in total)

You need Python 3.9 or newer.

```bash
pip install -r requirements.txt
python boost.py
python by_hand.py
python details.py
```

The first run downloads the California housing data through scikit-learn (20,640 neighborhoods from the 1990 US census, 8 columns).
Your output should match `expected-output.txt`. Ours came from Python 3.13, scikit-learn 1.9.1 and numpy 2.5.3; a different
scikit-learn version can move a last digit.

The scripts print errors in units of $100,000, so `0.525` means **$52,500**. "Error" is the typical miss (root mean squared error)
on 5,160 neighborhoods the model never saw.

## The terminal lines in the video

The video shows a few lines of the output at a time. These are the exact commands (macOS and Linux; on Windows, run the script and read the same lines in its output):

```
python by_hand.py | grep tree:                       # my one question against the library's
python by_hand.py | grep trees,                      # the loop with my own one-question trees
python boost.py | grep "deep +"                      # full trust, bigger trees: best after 6 trees
python boost.py | grep "1000 deep"                   # the same settings after 1,000 trees
python by_hand.py | grep "income =" | head -4        # raise the income, inside the data
python by_hand.py | grep "income =" | tail -3        # and past the edge of it
```

Each command runs the whole script first, so `boost.py` takes about a minute before its lines appear. The video cuts that wait. The numbers are in units of $100,000, so `0.571` is a miss of $57,100.

## What we measured

| # | Experiment | Typical miss on hidden neighborhoods |
|---|---|---|
| 1 | Guess the average ($206,300) every time | $115,900 |
| 1 | One yes-or-no question, found by hand: "income under $50,400?" | $96,600 (scikit-learn picks the same question and the same cut) |
| 1 | One tiny tree: 3 questions, 4 leaves | $85,800 |
| 2 | One giant tree: 14,891 leaves, up to 37 questions deep | **$0 on its homework, $73,300 on the exam** |
| 3 | 10 tiny trees, each trained on what is left, each trusted 30% | $69,500, already ahead of the giant |
| 4 | 100 tiny trees | **$52,500**, which is $20,800 better than the giant |
| 4 | 1,000 tiny trees | $47,700. Ten times the trees for $4,800 more (best at 977) |
| 5 | Break it: big trees (depth 6) trusted 100% | Best at 6 trees ($57,100), then worse: $64,500 at 100, $67,200 at 1,000, while its homework error falls to $84 |

The same loop with hand-written one-question trees (no library inside): 1 tree $106,300, 10 trees $81,200, 50 trees $65,400.

## The question a tree cannot answer

Take an ordinary neighborhood and raise only its income (300 tiny trees, rate 0.3). The highest income in the training data is $150,000.

| Income | Predicted price |
|---|---|
| $20,000 | $163,700 |
| $50,000 | $241,100 |
| $100,000 | $346,200 |
| $150,000 | $347,600 |
| $200,000 | $341,400 |
| $500,000 | $341,400 |
| $1,000,000 | $341,400 |

A tree can only answer with a leaf, and its leaves were cut from data it has seen. Past the edge of the data, the last leaf answers forever.

## Go break it

The video's homework. In `boost.py`, change one number:

```python
h = boost(1000, 0.05)      # was 0.3: each tree is now trusted 5% instead of 30%
```

Run `python boost.py` again and count how many trees you need now to match the old 100. (The printed label still says
"rate 0.3". It is a plain string; the numbers are the new ones.)

## Say this at work

Gradient boosting is many small trees, each trained on what the others still get wrong, each trusted only a little.
Three dials: how many trees, how big, how much trust. And it cannot predict outside the range it was trained on.

## Honest limits

- One dataset, one split (seed 12), and the dials were set by hand. Real projects tune them on validation data and stop adding trees automatically.
- The prices are from the 1990 census and the dataset caps them at about $500,000. Treat the dollars as a scoreboard, not as today's market.
- This is the idea in plain numpy plus a small tree. Libraries such as XGBoost, LightGBM and scikit-learn's own boosting add many speed and accuracy tricks that are not here.

## Further reading

- Grinsztajn, Oyallon, Varoquaux, "Why do tree-based models still outperform deep learning on typical tabular data?" (NeurIPS 2022): 45 datasets, tree models still ahead on medium-sized tables. https://arxiv.org/abs/2207.08815
