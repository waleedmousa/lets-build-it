# Runtime Labs 09 · I added four words to my prompt. Did it get better?

A small model sorts support messages for a pretend payments desk into five labels.
We change one line of its prompt and try to answer one question honestly: did that help?

Three files. `cases.py` is the test set: 30 messages, each with the label a person gave it.
`lab09.py` runs the five experiments from the video. `report.py` prints the scores.

It runs on a laptop. No cloud account, no API key.

## The five ideas, and where each one lives

| # | Idea | In one line | Where to look |
|---|---|---|---|
| 1 | A vibe check is not a test | Three messages you picked yourself will agree with you | Experiment 1 in `report.py` |
| 2 | A fixed test set | The same 30 messages for every prompt, so scores can be compared | `cases.py` |
| 3 | Test the grader too | The first grader scored good answers as 0 of 30. Read the failures before you trust a score | `strict()` and `lenient()` |
| 4 | Fixed and broke | A total is one number. List what the change fixed and what it broke | Experiment 4 in `report.py` |
| 5 | Run it more than once | With randomness on, the same prompt scored between 13 and 21 | `TEMPERATURE` and `SEEDS` |

## The three prompts

| Name in the code | What changed |
|---|---|
| `old` | The starting prompt. It ends with "Reply with the label only." |
| `four_words` | That last line becomes "Think step by step, then give the label." |
| `bank_rule` | The old prompt plus one line: "If the customer mentions their bank, it is a chargeback." |

## Check the numbers without running the model

The answers from our run are saved in `logs/answers.json`. This prints every number in the video from that file:

```bash
python report.py
```

## Run it yourself (about 5 minutes of setup, mostly the download)

You need Python 3.9 or newer.

```bash
pip install llama-cpp-python
curl -L -o model.gguf https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf
python lab09.py
```

The model is Qwen2.5-Coder 3B (about 2 GB). It is free to download and is published under the Qwen research licence, so read that licence before using it for anything beyond learning. Any other chat model in GGUF format works: save it as `model.gguf`.

The full run took about 12 minutes on a 2-core cloud CPU. It asks the model 549 questions and saves every answer to `logs/answers.json` as it goes, then prints the report. What we got is in `expected-output.txt`.

## What we measured

**Experiment 1, the vibe check.** The four words on three messages the old prompt gets wrong: the declined card, Canada and the opening hours (messages 13, 25 and 26). All three come back right. It looked like a win. It was three messages, picked because they were already broken.

**Experiments 2 and 3, the same 30 messages with randomness off.**

| Prompt | Strict grader | Lenient grader |
|---|---|---|
| old | 21 of 30 | 21 of 30 |
| four words | 0 of 30 | 23 of 30 |

The strict grader wants the answer to be exactly the label. With the four words, 29 of the 30 answers came back as `Label: refund` instead of `refund`, so every one was marked wrong. The lenient grader takes the last label mentioned in the answer.

**Experiment 4, fixed and broke, against the old prompt.**

| Change | Score | Fixed | Broke |
|---|---|---|---|
| four words | 23 of 30 | 3 (messages 13, 25, 26) | 1 (message 2, a double charge, now called a chargeback) |
| bank rule | 20 of 30 | 0 | 1 (message 17, a checkout that hangs after the code "my bank texts me", now called a chargeback) |

The bank rule had passed its own vibe check first: on three bank messages typed by hand (`BANK_VIBE`), the old prompt got 2 of 3 and the rule got 3 of 3. And message 9, "My bank reversed the payment after I reported fraud", the one the rule was written for, is still answered `refund`.

**Experiment 5, the same 30 messages five times at temperature 0.7, lenient grader.**

| Prompt | Five runs | Average |
|---|---|---|
| old | 13, 21, 21, 19, 21 | 19.0 |
| four words | 16, 15, 23, 15, 23 | 18.4 |
| bank rule | 12, 20, 20, 19, 20 | 18.2 |

The plus two from the four words is smaller than the spread between runs, so it is not proven. In the first run the old prompt invented two labels that are not on the list (`delivery_fee`, `shipping_region`), and the four-words prompt twice answered `Account Access`, which the lenient grader also marked wrong.

## Honest limits

- Thirty messages is a small test set. One message moves the score by 3.3 points. Real teams use hundreds.
- This is one small model on one task. Do not read these numbers as "step by step makes prompts worse". Read them as: measure it on your own cases.
- With randomness off, your scores should match ours or be very close. With randomness on (experiment 5) they can differ on another machine or another version of `llama-cpp-python`. Ours was 0.3.38 on Python 3.12.
- Even with randomness off, an answer can depend on what the model was asked just before. In the 30-message run the old prompt calls message 13 (the declined card) a chargeback. Asked alone, as the very first question, it answered `failed_payment`. Keep every answer, and run the whole set in the same order.
- Both graders only work because the answer is one label. Grading longer answers needs a different kind of grader.

## Homework

1. Add ten messages from your own product to `cases.py`, with the label you would give each one.
2. Add your favourite prompt trick to `PROMPTS` in `lab09.py`.
3. Run it, open `logs/answers.json`, and read ten failures before you look at the score.
4. Say what it fixed, what it broke, and whether the difference is bigger than the spread across five runs.

The line to keep: "I don't ship a prompt change on a feeling. I run it on a fixed set, I read the failures, I check what it broke as well as what it fixed, and I run it more than once."
