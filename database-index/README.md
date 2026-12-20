# Runtime Labs 13 · Find 1 passenger in 1,000,000

The database index, built by hand and then checked on a real database. One table of 1,000,000 passengers, one question:
find passenger 83,786,243. The slow way checks 734,113 rows. The fast way reads 3 signs.

Four small files, standard library only (nothing to install).
`index.py` is the main lab: the full scan, a B-tree built by hand, then SQLite with and without an index.
`more_experiments.py` covers the sorted list, how the tree grows, what indexes cost on writes, and the queries that waste an index.
`two_more_checks.py` asks for a passenger who is not there, and builds an index on the function itself.
`make_db.py` writes `passengers.db`, so you can repeat the terminal session from the video.

## Run it (under a minute)

```bash
python index.py
python more_experiments.py
python two_more_checks.py
```

Your output should match `expected-output.txt` line for line, except the timings. Those are my machine's numbers
(Python 3.13, SQLite 3.53.1); yours will differ. The two words will not: SCAN and SEARCH.

## What we measured

| # | Experiment | Result |
|---|---|---|
| 1 | Walk every gate (full scan) | 734,113 rows checked to find one passenger. Not on the list: all 1,000,000 |
| 2 | Sort the list, halve it each time (binary search) | 19 checks. But one late arrival moves everyone behind it |
| 3 | Three signs (a B-tree, 100 entries per sign) | Door 83, door 3, seat 5: 3 signs read. 10 million rows: 4. 1 billion: 5 |
| 4 | A real database (SQLite) | Without an index the plan says SCAN: 21.8 ms. `create index` took 0.32 s. Then SEARCH: 0.0035 ms, 6,186× faster |
| 4 | A passenger who is not on the list | 27.1 ms with no index, 0.0035 ms with it |
| 4 | A range (`between`) | SEARCH again: 14 passengers in 0.48 ms |
| 5 | `where lower(name) = ...` with an index on `name` | Back to SCAN: 57 ms instead of 0.023 ms |
| 5 | `where name like '%786243'` | SCAN: the signs are sorted from the first letter |
| 5 | The fix: an index on `lower(name)` | SEARCH again |
| 5 | Insert 200,000 rows with 0, 1 and 5 indexes | 0.09 s, 0.21 s, 0.82 s: about 9× slower with five |

## The terminal session from the video

The shell in the video is the one that ships inside Python (3.12 or newer):

```bash
python make_db.py
python -m sqlite3 passengers.db
```

```sql
explain query plan select name from passengers where id = 83786243;      -- SCAN passengers
create index by_id on passengers(id);
explain query plan select name from passengers where id = 83786243;      -- SEARCH ... USING INDEX by_id (id=?)
explain query plan select name from passengers where id between 83786243 and 83787243;

create index by_name on passengers(name);
explain query plan select id from passengers where name = 'p83786243';          -- SEARCH
explain query plan select id from passengers where lower(name) = 'p83786243';   -- SCAN: the index is wasted
create index by_lower_name on passengers(lower(name));
explain query plan select id from passengers where lower(name) = 'p83786243';   -- SEARCH again
```

## Go break it

Start with your own slowest query. Put `EXPLAIN QUERY PLAN` in front of it (in PostgreSQL and MySQL: `EXPLAIN`) and look for one word.
If it says SCAN, index the column in the `WHERE`, and do not wrap that column in a function.

## Say this at work

"Before I add an index, I run EXPLAIN on the slow query. If it says SCAN, I index the column in the WHERE.
I don't wrap that column in a function. And I count what the index costs on writes."

## Honest limits

- One table, in memory, on one machine. The timings are a scoreboard for this run, not a benchmark.
- The B-tree here is built once from sorted data. It does not insert or split; a real database does that part for you.
- Real databases add indexes on several columns at once, caches, and planners that sometimes choose a scan on purpose. And they are right.
