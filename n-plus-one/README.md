# Runtime Labs 16 · The N+1 query: 1 line of code, 1,001 questions

A page shows the latest 1,000 orders with their product names. The code mentions the database on one line.
The database receives 1,001 questions. On the laptop it takes 12 ms and looks perfect. On a real network it takes
a second and a half. Nobody wrote a slow query: every single one of those questions is fast, and that is why nobody catches it.

This lab builds the bug by hand (with a tiny ORM, so you can see where the hidden questions come from), fixes it two ways,
writes a test that stops it coming back, and then breaks both fixes.

The shop is the one from Labs 13 to 15: 10,000 products and 1,000,000 orders. This lab adds suppliers, 5 photos and
20 reviews per product, and a long description on every product.

| File | What it is |
|---|---|
| `lab.py` | The five experiments and the expert bench. Includes the tiny ORM, a small database server (one line of SQL in, the rows out) and the query budget |
| `shop.py` | Builds `shop16.db` the first time (a few seconds, about 44 MB) |
| `base_shop.py` | The shop from Labs 13 to 15 (`shop.db`), which `shop.py` extends |
| `expected-output.txt` | The output of our run: the source of every number in the video |

## Run it

No installs. Python's standard library only. On our machine the whole lab took about 10 seconds, including building the shop the first time:

```bash
python lab.py            # everything
python lab.py 1 2        # only experiments 1 and 2
python lab.py a b c      # only the expert bench
```

The counts (questions, rows, kilobytes) should match `expected-output.txt` exactly. The times will not: they depend on
your machine and on what else it is doing. On a second run of ours the 1,534 ms came out as 1,389 ms, and the 1,001 was still 1,001.

## What we measured

| # | Experiment | Result |
|---|---|---|
| 1 | The innocent loop | `order.product.name` inside a loop over 1,000 orders: 1 line that mentions the database, 1,001 questions. With the database inside the program: 11.8 ms |
| 2 | The trip | The database as a server on the same machine: 142.5 ms. One millisecond away: 1,534.0 ms |
| 2 | Fix 1: one JOIN | 1 question, 35.5 ms: 43 times faster |
| 2 | Fix 2: two questions (the orders, then all their products at once) | 2 questions, 45.3 ms |
| 3 | Catch it: the log | The same question 1,000 times in a row, only the id changes |
| 3 | Catch it: a query budget in a test | "this page asked the database 1,001 questions. The budget is 5." The JOIN page passes with 1, the two-question page with 2 |
| 4 | It grows | Add the supplier's name (`order.product.supplier`): 3,001 questions. Written carefully: 2,001. One question with two JOINs: 1 |
| 4 | It hides in test data | A page of 10 rows asks 11 questions. 100 rows: 101. 1,000 rows: 1,001. 10,000 rows: 10,001 |
| 5 | Break fix 1: JOIN everything | 100 products with their 5 photos and 20 reviews in one JOIN: 10,000 rows instead of 2,600, and the counts for product 1 come back as 100 reviews and 100 photos (the truth: 20 and 5). Three questions instead: 100 + 500 + 2,000 = 2,600 rows, every count right |
| 5 | Break fix 2: one giant list | 50,000 ids in one `IN (...)`: `OperationalError: too many SQL variables`. The same ids 1,000 at a time: 50 questions |
| Bench | N+1 times a slow question | Units sold for 100 products, one slow question each: 3.7 s. One question with `GROUP BY`: 65 ms (57 times faster). With the Lab 13 index the loop drops to 13.2 ms, and it is still 100 trips |
| Bench | Page 50,000 | `OFFSET 0`: 0.053 ms. `OFFSET 999980`: 11.5 ms. "After the last id I saw" (`where id > ?`): 0.034 ms, 338 times faster |
| Bench | `select *` | 1,000 products: 1,158 KB travelling to show two columns that weigh 22 KB. 53 times more data |

## The rule

- A row has **one** of something (an order has one product): JOIN it.
- A row has **many** of something (photos, reviews): ask for each list separately, and send long lists in pieces.

Your ORM already has both, usually as one word in the query:

| | The JOIN | The separate list |
|---|---|---|
| Django | `select_related` | `prefetch_related` |
| SQLAlchemy | `joinedload` | `selectinload` |

## Seven tricks to take to work

1. Count the questions. Print the number of queries on every page while you develop. 11 is fine; 400 is a bug you haven't met yet.
2. Put a budget in your tests: "this page, 5 questions". It fails on the laptop, before the customer ever sees it.
3. Test with real amounts of data. 10 rows hide everything.
4. JOIN the ones. Ask separately for the manys.
5. Ask only for the columns you show.
6. For deep pages: "after the last one I saw". Never "skip a million".
7. This is not a database bug, it is a loop bug. Any loop that talks to something outside your program (a database,
   another service, a cache) deserves one question: could I send the whole list once?

## Go break it

Pick the slowest page you own. Turn on the query log, load the page once, and count. If the number surprises you,
you have just found a free speed-up.

## Say this at work

"I count queries per page, not just milliseconds. If the same query repeats with a different id, it's an N+1.
I join the single relations and batch the lists. And I put a query budget in the tests so it can't come back."

## Honest limits

- One machine, SQLite, and a network delay added on purpose (a 1 ms `time.sleep` in the small server). Your database
  and your network will give other times. The counts do not change: 1,001 is 1,001 everywhere.
- The ORM here is about ten lines, written to show the mechanism. Real ORMs (Django, SQLAlchemy, Rails)
  load related rows lazily in the same way by default, and each has its own switches for it.
- The "too many SQL variables" limit is SQLite's. Other databases have their own limits on the size of one statement.
