# Runtime Labs 17 · Message queues: 599 orders vanished. No error, no log

A customer pays. The screen says "thank you, your order is confirmed". 599 of those orders were never shipped.
The program restarted once, and its to-do list was only in its memory.

Everybody draws a queue as one innocent arrow between two boxes. This lab builds the queue by hand (one table and
three moves: send, receive, done) and then finds the ways that arrow loses an order, sends it twice, or stops the
whole kitchen.

The picture: a restaurant kitchen. The waiter writes a ticket and clips it on the rail (your checkout puts a message
on the queue). The cooks take tickets when they are free (your workers). Everything interesting happens to the ticket.

| File | What it is |
|---|---|
| `lab.py` | The queue (about 15 lines), the five experiments and the expert bench |
| `expected-output.txt` | The output of our run: the source of every number in the video |

## Run it

No installs. Python's standard library and SQLite only:

```bash
python lab.py            # everything
python lab.py 2          # only experiment 2 (the real kill)
python lab.py a b c d    # only the expert bench
```

The whole lab takes about 15 seconds. Experiment 2 really kills a running process, so the exact moment moves a little
from run to run: on our second run it printed 400 shipped and 600 gone instead of 401 and 599, and the waits in
experiment 1 moved by one (60 ms, 1 microsecond). Every other line came out identical to `expected-output.txt`.
The run leaves `queue.db` and two `shipped_*.txt` files behind; they are safe to delete.

## What we measured

| # | Experiment | Result |
|---|---|---|
| 1 | The checkout that waits | Three jobs done while the customer waits: 61 ms. The same jobs written on a queue: 2 microseconds |
| 1 | The email service goes down | Jobs done in the checkout: 50 of 50 customers cannot buy. Jobs on the queue: 0 of 50 notice, 50 emails wait |
| 2 | The order that vanished | Queue in memory, 1,000 orders, program killed mid-way: 401 shipped, 599 gone. No error, no log, nothing to retry |
| 2 | The same kill, queue on disk | 400 shipped before the crash, 601 still on the queue. Restart the worker: 1,000 of 1,000 shipped, 0 lost, 1 shipped twice |
| 3 | Cross it off, then do the work (at most once) | The worker dies on about 5% of jobs: 27 of 1,000 emails never sent, 0 sent twice |
| 3 | Do the work, then cross it off (at least once) | 0 never sent, 24 sent twice |
| 4 | Do the work, cross it off, and remember what you already did | 0 never sent, 0 sent twice. 25 repeats arrived and were refused |
| 5 | One bad message, retry forever | 6 of 1,000 orders handled. Message 7 tried 99,994 times |
| 5 | Three tries, then set it aside | 999 of 1,000 handled. Message 7 tried 3 times and kept with its reason: `invalid literal for int() with base 10: 'three'` |
| Bench A | The queue that only grows | 120 orders a second in, one worker doing 100 a second: after 60 minutes 72,000 waiting and a new order waits 720 s. Two workers: 0 |
| Bench B | The timeout that is too short | Job takes 3 s, message hidden for 2 s, two workers, zero crashes: 99 of 100 jobs done twice. Hidden for 10 s: 0 |
| Bench C | The retry storm | Service down for 30 s, 1,000 jobs. Retry right away: 300,000 calls into the dead service. Wait 1, 2, 4, 8 s: 5,000 calls, but 1,000 in the busiest second after it recovers. Add a random share to each wait: 47 |
| Bench D | The message that was never sent | Save the order, then send the message, server dies between the two 1 time in 1,000: 15 of 10,000 orders saved with no message. Order and a note-to-send in one transaction (an outbox): 0, and the 15 checkouts fail cleanly |

## Eight tricks to take to work

1. The to-do list lives on disk, never only in memory.
2. Cross it off after the work, not before.
3. Every job carries a number and every worker checks it. Safe to run twice, or it's not ready for a queue.
4. Three tries, then the spike (a dead-letter queue), and an alarm on the spike.
5. Hide a ticket for longer than your slowest job. Not your average job: your slowest.
6. Retries wait longer every time, with a random share.
7. Alarm on the age of the oldest ticket, not on errors. A queue in trouble doesn't make errors, it makes silence.
8. Put the order number on the ticket, not the whole order. Let the worker fetch the fresh data.

## Go break it

Find one queue at work and ask four questions. What happens if the worker dies mid-job? What happens if the same job
runs twice? Where do bad messages go? And who reads them? Any "I don't know" is your next ticket.

## Say this at work

"A queue gives me at-least-once, so every consumer has to be safe to run twice. I acknowledge after the work.
Poison messages go to a dead-letter queue with an alarm, and I watch the age of the oldest message."

## Honest limits

- The jobs are pretend jobs (a 20 ms sleep, a line written to a file).
- Three of the four bench tests (A, B and C) run on simulated time (A is plain arithmetic), so they finish in a moment and print the same numbers every time. The kill in experiment 2 is real.
- Your queue is probably a product, not a table like this one. It has these same settings under its own names: when to acknowledge, how long a taken message stays hidden, how many tries, and where dead letters go. Now you know what each one is for.
