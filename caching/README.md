# Runtime Labs 14 · 1,995 customers saw the wrong price

Caching, built by hand on one small shop: 10,000 products, 1,000,000 orders, and one slow question
(how many of this product were sold?). Nothing crashed, no error, no alert. The cache did exactly what it was told:
remember the answer for five minutes. This lab shows what to keep, for how long, what happens the second it expires,
and when a cache makes things slower.

Three small files, standard library only (nothing to install).
`shop.py` builds the shop the first time you run anything (`shop.db`, about 13 MB, a few seconds).
`lab.py` is the five experiments from the video.
`pro.py` is the expert bench: six things that only show up when real people use the thing.

## Run it

```bash
python lab.py        # all five experiments (experiment 1 really runs 2,000 slow page views, so give it a couple of minutes)
python lab.py 3      # only experiment 3
python pro.py        # the expert bench, a to f
python pro.py c      # only bench c
```

Your output should match `expected-output.txt` and `expected-output-pro.txt` line for line, except the timings.
Those are my machine's numbers; yours will differ. The counts (689, 1,995, 1,310, 271) will not.

## What we measured

| # | Experiment | Result |
|---|---|---|
| 1 | Don't ask twice | One page from the database: 28.0 ms. The same page from a dict: 21 ns (1,340,848× faster). But 2,000 page views only got 3.3× faster (62.1 s became 18.7 s): 689 views were first-time asks. Hit rate 65.5% |
| 1 | The average lies (`pro.py a`) | Average wait 11.6 ms. The middle view waited 1.6 microseconds, and 34.5% paid the full trip. Slowest 1%: 43 ms or more |
| 2 | How big is the shelf (LRU) | 10 slots answer 22.7% of page views, 100 slots 52.7%, 1,000 slots 77.9%, all 10,000 products 92.6%. A cache with no limit kept 7,448 pages and never threw one away |
| 2 | The rule matters | Same 100 slots: least recently used 52.7%, oldest first 47.5% |
| 3 | How long is an answer true (TTL) | The price drops at second 100.5. Keep 5 minutes: 1,995 customers saw the old price, 2 queries. Keep 1 minute: 195, 10 queries. Keep 1 second: 5, 600 queries |
| 3 | Forget on change (invalidation) | 0 customers saw the old price, 3 queries |
| 4 | The stampede | 50 requests the instant the best seller expires: the slow query ran 50 times, the last answer came after 726 ms. With a lock and a second look: it ran once, everyone was served within 30 ms |
| 4 | Serve the old one while you fetch the new one (`pro.py f`) | 49 of 50 answered within 0.01 ms with the old page, the slow query still ran once |
| 5 | Too much in the key: `(product, visitor)` | Hit rate 0.0%, 2,000 queries, 2,000 entries nobody will read again |
| 5 | Too little in the key (`pro.py e`) | The page greets the visitor, the key is only the product: 1,310 of 2,000 visitors were greeted with someone else's name. The hit rate stayed at 65.5% |
| Bench | The speed bump | A cache server in another process answers in 48 microseconds. In front of the slow page that is 581× faster. In front of an indexed lookup (3.7 microseconds) it is 13× slower |
| Bench | The dead link (`pro.py b`) | 2,000 clicks on 20 deleted products: 2,000 trips to the database. Keep "not there" too: 20 trips |
| Bench | Everything expires together (`pro.py c`) | 1,000 entries, all with a lifetime of exactly 5 minutes: 271 trips in one second, 15× a normal second. Lifetimes between 4 and 6 minutes: worst second 58 |
| Bench | The crawler (`pro.py d`) | 100 slots: 52.7% of customer views answered. With a crawler reading every page once: 42.1%. Shelve only on the second ask: 58.2% |

## The code on the board

The video writes these on the whiteboard with the lesson's own words: the shelf is the cache, the warehouse is the database.
In `lab.py` the same ideas are the `LRU` and `TTL` classes and `experiment_4`.

```python
def page(p):                              # experiment 1: the whole idea, in four lines
    if p in shelf: return shelf[p]
    shelf[p] = warehouse(p)
    return shelf[p]

shelf.move_to_end(p)                      # experiment 2: just asked for, so it goes to the back of the line
shelf.popitem(last=False)                 # full? the one nobody asked for the longest goes

def update_price(p, new):                 # experiment 3: the code that changes the price tells the shelf
    db.set_price(p, new)
    shelf.forget(p)

with lock:                                # experiment 4: one goes to the warehouse, the rest wait
    if p not in shelf:                    # one more look once you are inside
        shelf[p] = warehouse(p)

shelf[p] = answer                         # the dead link: keep the answer even when it is None ("not there")
```

## Six tricks to take to work

1. Put a version in every key (`product:v2:9291`). When the page changes shape, bump the number and every old entry is gone.
2. When the data changes, delete the entry. Don't write the new value into the cache yourself: two racing updates can leave the older one.
3. Random lifetimes. Always.
4. Keep "not there" on the shelf too, with a short lifetime.
5. Watch two numbers, and neither is the average: the hit rate and the slowest 1%.
6. Switch the cache off in a test and see if the database survives. Every restart is an empty shelf.

And trick zero: before you cache a slow query, try making it fast. A cache is a loan. An index is a fix
([Lab 13](../database-index/)).

## Go break it

Find one cache at work and ask three questions. What is the hit rate? What is the lifetime? And what happens the second it expires?
If nobody knows, you just found your next task.

## Say this at work

"Before I add a cache, I measure what's slow and how often the same question repeats. Every entry gets a size limit and a
random lifetime. I delete it when the data changes. And I watch the hit rate and the slowest one percent."

## Honest limits

- One machine and simulated visitors. The timings are a scoreboard for this run, not a benchmark.
- The cache server in experiment 5 sits on the same computer. On a real network that trip gets longer.
- The stampede is 50 threads in one process. With many servers you need a lock they all share.
- Real cache servers (Redis, Memcached) add their own eviction settings; counting how often an entry is asked for, not only how recently, is the LFU family.
