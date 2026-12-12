# Runtime Labs 11 · Four rate limiters, and what each one quietly lets through

The rule is 100 requests a minute. This folder holds the four classic guards that enforce it, each
under 10 lines of logic, and the script that runs every experiment from the video.

Two files, no installs:

- `limiters.py`: the four designs. Each one answers `allow(now)` with `True` or `False` for one user.
- `lab11.py`: runs the five experiments and prints every number in the video.

## Run it (about 15 seconds)

You need Python 3.9 or newer.

```bash
python lab11.py
```

It prints the lines in `expected-output.txt`. Experiments 1 to 4 use a simulated clock, so their
numbers are the same every time. Experiment 5 uses real threads, so the "counter" numbers in the
delayed runs change from run to run. That is the point: a race condition gives a different wrong
answer each time. The video shows run 2 of our recorded output, where the counter said 28.

## The four guards

| Design | What it keeps in memory | The catch |
|---|---|---|
| Fixed window | 2 numbers: which minute, and the count | Two bursts either side of the reset pass in under a second: 200, not 100 |
| Sliding log | 1 timestamp per request still in the window (100 for one user) | Exact, but 1 million users means up to 100,000,000 timestamps |
| Sliding counter | 3 numbers: this minute, its count, last minute's count | An estimate: one request slipped through (101) |
| Token bucket | 2 numbers: tokens left, and when it last looked | It starts full, so a steady attacker gets 199 in the first minute |

## What we measured

| # | Experiment | Result |
|---|---|---|
| 1 | Fixed window | 300 requests at once: 100 pass. 100 just before the minute ends and 100 just after (0.9 s apart end to end): all 200 pass, and each minute reports 100 |
| 2 | Sliding log | Same boundary attack: first 100 pass, the second 100 are all rejected. Memory for one user: 100 timestamps |
| 3 | Sliding counter | Same boundary attack: 101 pass, with 3 numbers per user |
| 4 | Token bucket | Boundary attack: 101. A steady 10 requests a second for five minutes (3,000 requests): 199, 100, 100, 100, 100 per minute |
| 5 | Production | Two servers with their own counters: 200 of 1,000 pass. One shared counter: 100 in five runs out of five. With a 2 ms delay to reach the counter: all 1,000 pass in five runs out of five, and the counter ends far below 1,000. With a lock around read, check and write: 100 in five runs out of five |

## Homework

Change one number. In `lab11.py`, make the token bucket `TokenBucket(size=10)` for the steady
attacker and run it again. How many get through in the first minute now?

## An honest note on scale

The clock in experiments 1 to 4 is simulated, and there is one user. Real systems add clocks that
disagree between servers, counters that expire, and regions that sync late. On a shared store like
Redis, the fix from experiment 5 is a script that runs check-and-count as one atomic step.

## Further reading

- Cloudflare, "How we built rate limiting capable of scaling to millions of domains" (7 June 2017): the sliding counter trick.
- Stripe, "Scaling your API with rate limiters": a token bucket that deliberately lets users burst above the cap.
