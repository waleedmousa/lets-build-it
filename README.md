# Let's Build It

Code for the **Let's Build It** series on [Runtime Explained](https://www.youtube.com/@runtime_explained).

Each episode builds one real thing in under 3 minutes. Every folder here holds the exact code shown on screen, so you can copy it, run it, and change it.

| Episode | What you build | Folder |
|---|---|---|
| Vector Databases | Search that understands meaning, with Chroma | [`vector-databases/`](vector-databases/) |
| Tiny LLM (EP 10) | A tiny language model in five blocks and 70 lines, then two experiments that break it | [`tiny-llm/`](tiny-llm/) |
| RAG from scratch (EP 11) | Chat with your own documents in one 26-line file, break it, then scale it up as homework | [`rag/`](rag/) |
| Jev hands-on (EP 12) | Sort a support inbox with typed questions: setup, first call, the trap and the fix | [`jev/`](jev/) |
| Snake that teaches itself (EP 13) | An AI that learns Snake by itself in about 50 lines and 2 seconds, two ways to break it, and one upgrade | [`snake/`](snake/) |
| 100 birds that learn to fly (EP 14) | A tiny neural network (25 numbers) trained by evolution in about 60 lines, two ways to break it, and an exam | [`birds/`](birds/) |
| AI image generator (EP 15) | A diffusion model in 74 lines that turns random dots into a picture, two ways to break it, and your own drawing as homework | [`image-generator/`](image-generator/) |
| A tiny Shazam (EP 16) | Name a song from 3 noisy seconds in about 50 lines: picture, dots, pairs, vote. Plus every test from the video and a helper for your own WAV files | [`shazam/`](shazam/) |
| A blockchain you can rob (EP 17) | A working chain in 39 lines with no installs: fingerprints, mining, a check that demands proof of work, and three attempts to cheat it | [`blockchain/`](blockchain/) |
| A real AI agent (EP 18) | An agent from an empty file in 48 lines: a local model, two tools and a loop that tidies a desk. Two ways to break it, including prompt injection | [`tiny-agent/`](tiny-agent/) |
| An AI that learns to drive (EP 19) | A car that learns to steer by riding along with a teacher: six numbers, 56 lines, no installs. A perfect teacher breaks it | [`learns-to-drive/`](learns-to-drive/) |
| Tiny LLM, part 2: teach it to chat (EP 20) | The EP 10 model turned into a chatbot: new data, a stop sign and one new block. Every test from the video included | [`tiny-chatbot/`](tiny-chatbot/) |

## Runtime Lab

The long videos on the same channel. Each lab is one full build, taught the same way: guess it, run it, break it, rewind it.

| Lab | What you build | Folder |
|---|---|---|
| #1 How AI agents actually work: build one from scratch | A coding agent in one Python file: a model, three tools, a loop and a harness that checks. Plus all six runs from the video, including the ones where it cheats | [`coding-agent/`](coding-agent/) |
| #3 Build a tiny language model from scratch | Six models on one public-domain book, from "knows nothing" to a small transformer, each scored the same way. Tokens, next-token prediction, loss, training, attention, temperature | [`tiny-language-model/`](tiny-language-model/) |
| #4 This AI is 99.83% accurate. It catches zero fraud | A useless fraud detector, a working one, and the five ideas that tell them apart: class imbalance, the confusion matrix, precision and recall, the threshold, cost | [`fraud-detector/`](fraud-detector/) |
| #5 I deleted an AI's brain, one piece at a time | GPT-2's 144 attention heads switched off one at a time, a floor at a time, and for good. Ablation, redundancy, specialisation, pruning | [`head-surgery/`](head-surgery/) |
| #6 I tried to rob my own payment system 5 ways | One tiny shop written twice, junior and senior, and five robberies run on both. The trust boundary, idempotency, race conditions, money as whole numbers, signatures. No installs | [`payment-heist/`](payment-heist/) |
| #7 I fed an AI lies: how many until it believed them? | A small model, 30 easy questions and about 700 answers counted by code. Memory and context, knowledge conflict, framing, why a warning is not a lock, and the check that caught the lies | [`fed-it-lies/`](fed-it-lies/) |
| #8 I gave an AI agent a (fake) credit card | A shopping agent, a pretend card and ten errands, run again as three guardrails are added. Side effects, guardrails in code, the same order once, a human in the loop, receipts not reports | [`agent-with-a-card/`](agent-with-a-card/) |
| #9 I added four words to my prompt. Did it get better? | One prompt line changed, measured five ways on 30 support messages: a vibe check, a fixed test set, a grader that scored good answers 0 of 30, what the change fixed and broke, and five runs with randomness on. Every answer saved | [`prompt-evals/`](prompt-evals/) |
| #10 I rebuilt Git in 60 lines of Python | A tiny Git that the real Git can read: a file becomes a blob, a folder becomes a tree, a commit is four lines. Then five experiments, including one flipped byte and one fixed typo that changes every commit ID | [`git-from-scratch/`](git-from-scratch/) |
| #11 My rate limit was 100. The server got 1,000 | Four rate limiters in under 10 lines each (fixed window, sliding log, sliding counter, token bucket), the same attacks against all four, then two servers and a real race between 50 threads on one shared counter | [`rate-limiters/`](rate-limiters/) |
| #12 One giant tree lost to 100 tiny trees | Gradient boosting by hand on California house prices: guess the average, one tiny tree, a giant tree that memorizes 15,480 neighborhoods, then 100 tiny trees trained on what is left. Plus the settings that break it and the question a tree cannot answer | [`gradient-boosting/`](gradient-boosting/) |
| #13 Find 1 passenger in 1,000,000 | The database index: walk every row (734,113 checks), sort and halve (19), then a B-tree built by hand (3 signs). Checked on SQLite with `EXPLAIN QUERY PLAN`: SCAN becomes SEARCH. Plus the queries that waste an index and what five indexes cost on every insert | [`database-index/`](database-index/) |
| #14 1,995 customers saw the wrong price | Caching by hand on one shop: the four-line cache (28 ms becomes 21 ns, and why 2,000 page views only got 3.3× faster), a shelf with a size (LRU), a lifetime (TTL) and the stale price, the stampede when a best seller expires, and the key that breaks everything. Plus an expert bench: the speed bump, the dead link, lifetimes that all end together, and the crawler | [`caching/`](caching/) |
| #15 An MCP server from scratch: 43 lines, no library | The Model Context Protocol by hand: three messages (discover, list, call), four tools over the shop, the official client plugged in, a small local model that gets 20 of 20, lazy descriptions that drop it to 13, and three attacks on our own shop. Plus an expert bench: errors written for the model, the menu tax, two servers behind one door, and the menu that changes after you approved it | [`mcp-from-scratch/`](mcp-from-scratch/) |
| #16 1 line of code, 1,001 questions | The N+1 query by hand on one shop: a tiny ORM where `order.product.name` in a loop turns 1 line into 1,001 questions (12 ms on the laptop, 1,534 ms with the database 1 ms away), two fixes (one JOIN: 43× faster; two questions), a query budget test that catches it by counting, one more dot that makes it 3,001, and the two fixes breaking: a JOIN that returns 10,000 rows and wrong counts, and 50,000 ids in one list. Plus an expert bench: N+1 times a slow question, page 50,000 with OFFSET, and `select *` | [`n-plus-one/`](n-plus-one/) |
| #17 599 orders vanished. No error, no log | Message queues by hand: a queue in one SQLite table (send, receive, done), then every way it loses, repeats or jams an order. A real kill of a program whose to-do list was only in memory (401 shipped, 599 gone), at-most-once against at-least-once (27 lost or 24 twice), the worker that remembers (0 and 0), one poison message that stops 993 good orders, and the dead-letter queue. Plus an expert bench: the queue that only grows, the timeout that is too short, the retry storm, and the outbox | [`message-queues/`](message-queues/) |

## Off the Sheet

A second series on the same channel: one box from a cheat sheet, used for real. The cheat sheet is The Python Line Map.

| Episode | The box | Folder |
|---|---|---|
| 1. We set a trap for an AI | Data Analyst line, stop 7: a join that silently multiplies rows, and `validate="m:1"`, the one argument that stops it | [`off-the-sheet/01-join-trap/`](off-the-sheet/01-join-trap/) |

Bonus (no video): [`off-the-sheet/bonus-load-a-file/`](off-the-sheet/bonus-load-a-file/), stop 1 of the same line: loading a file, real dates, and scanning a 5-million-row file.

## How to use this repo

1. Pick an episode folder.
2. Follow its README. Each one lists the install line, the run command and the output you should see.
3. Swap in your own data.

## License

MIT. Use the code however you like.
