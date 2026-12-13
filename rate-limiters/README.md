# Runtime Labs 11 · My rate limit was 100. The server got 1,000

Four classic rate limiters, each under 10 lines of Python, all given the same rule: **100 requests a minute**.
Then the same attacks against all four, a second server, and a real race between 50 threads.

Two files. `limiters.py` holds the four limiters and the attacks (57 lines, standard library only).
`lab11.py` runs everything in the video and prints every number you saw on screen.

## The four designs

| Design | How it decides | What it remembers per user | Class |
|---|---|---|---|
| Fixed window | Cut time into minutes. Count inside the current minute | 2 numbers | `FixedWindow` |
| Sliding log | Keep the time of every request from the last 60 seconds | up to 100 numbers | `SlidingLog` |
| Sliding counter | Two counts (this minute, last minute) and a weighted estimate | 3 numbers | `SlidingCounter` |
| Token bucket | 100 tokens, refilled at 100 a minute. One request, one token | 2 numbers | `TokenBucket` |

## Run it (a few seconds)

You need Python 3.9 or newer. Nothing to install.

```bash
python lab11.py
```

It prints the same lines as `expected-output.txt`. The clock is simulated, so every line is identical on
every machine, except one: the three `race` lines use real threads. In those, "allowed" should match ours.
The counter reading in the middle line changes on every run (ours said 28 in the video; we have also seen
values from 27 to 40).

## What we measured

| # | Test | Result |
|---|---|---|
| 1 | Boundary burst: 100 requests just before the minute ends, 100 just after | Fixed window let **200** through in under a second. Sliding log 100. Sliding counter 101. Token bucket 101 |
| 2 | 300 requests at once | All four: 100 pass, 200 rejected |
| 3 | Memory for one user | Fixed window 2 numbers, sliding log 100, sliding counter 3, token bucket 2 |
| 4 | A steady 10 requests a second for 5 minutes (3,000 requests) | Token bucket let **199** through in the first minute (100 saved up + 99 refilled), then exactly 100 a minute. 599 in total. The other three: 100 every minute |
| 5 | Two servers, each with its own counter, 1,000 requests | 200 pass. Every server adds its own 100 |
| 6 | One shared counter, 50 threads, 1,000 requests, read then write with no pause | 100 pass, five runs out of five |
| 7 | Same test with 0.5 ms between the read and the write | **All 1,000 pass**, five runs out of five, and the counter ends near 28 |
| 8 | Same test with check-and-count inside a lock | 100 pass, five runs out of five |

## Go break it

The video's homework: make the bucket 10 instead of 100. In `TokenBucket`, change the two `LIMIT`s that
set the bucket size (the two circled in the video) and leave the refill rate alone:

```python
def __init__(s): s.tokens, s.last = 10.0, None
...
s.tokens = min(10, s.tokens + (t - s.last) * LIMIT / WINDOW)
```

Run `python lab11.py` again and look at the token bucket's first minute.

## Three questions to take to work

1. Which window?
2. How much burst do we forgive?
3. Is check-and-count one atomic step?

## Honest limits

- The clock is simulated and there is one user. Real systems add clocks that disagree, counters that expire and regions that sync late.
- The race test uses Python threads and a short sleep to stand in for the network hop to a shared store. It shows the bug; it is not a benchmark.
- On a shared store such as Redis, the fix is a script that runs atomically. That is not built here.

## Further reading

- Cloudflare, "How we built rate limiting capable of scaling to millions of domains" (2017): the sliding counter in production.
- Stripe, "Scaling your API with rate limiters": why their request limiter allows a short burst.
