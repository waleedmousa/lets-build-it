# How AI Agents Actually Work: Build One in 59 Lines

Runtime Lab #1 from Runtime Explained. A working coding agent in one Python file:
a model, three tools, a loop, and a harness that checks the work.

It runs on a laptop. No cloud account, no API key.

## The six ideas, and where each one lives in the code

| # | Idea | In one line | Where to look in `agent.py` |
|---|---|---|---|
| 1 | A model only writes text | Text in, text out. It cannot touch your files. | `llm = Llama(...)` |
| 2 | Tool calling | The model writes a request. Our code does the action. | `read_file`, `run_command`, `replace_line` |
| 3 | The agent loop | Ask, act, report, repeat. The conversation so far is the context. | `for step in range(...)` and `messages` |
| 4 | The system prompt | Role and rules, in words. What truly matters goes in code, as a guardrail. | `SYSTEM`, and `if "test" in path:` |
| 5 | Verification | Never trust the self-report. Check with a fact. | `check.returncode == 0` |
| 6 | Tool design | If the agent keeps failing, look at the tool first. | numbered lines and `replace_line` |

## Set up (about 5 minutes, mostly the download)

```bash
pip install llama-cpp-python
curl -L -o model.gguf https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf
```

The model is Qwen2.5-Coder 3B (about 2 GB). It is free to download and is published
under the Qwen research licence, so read that licence before using it for anything
beyond learning.

## Run the final agent

```bash
python agent.py
```

It reads the test, reads the code, replaces one line, and the harness confirms the
tests pass. On my machine: 8 steps, 53 seconds.

**Your run will not be identical, and that is normal.** A small model is sensitive to
tiny things, even the name of the folder you put it in. I ran this exact file from
6 different folders:

- 6 out of 6 times it fixed the bug and the tests passed.
- 3 out of 6 times it finished cleanly in 8 steps and said "done".
- 3 out of 6 times it fixed the bug, kept re-reading files, and ran out of its 10 steps.

So when it runs out of steps, the harness checks one last time and prints the truth:
`ran out of steps. Harness final check: PASS`. That last check is the whole lesson of
the video: we never trust what the agent says, we check.

The agent really edits `shop/cart.py`. To get the bug back:

```bash
git checkout shop
```

## Watch all six runs from the video

```bash
python stages.py 1
```

Then 2, 3, 4, 5 and 6. Each run starts from a fresh copy of the broken shop
(in a folder called `work`), so you can run them in any order.

| Run | What was added | What happened |
|---|---|---|
| 1 | Nothing. The bare loop. | Tried to change the test answers, in the wrong file, 9 times. Gave up. |
| 2 | Three rules and a lock on the test file. | Never opened the code. Edited a file it imagined, 9 times. Gave up. |
| 3 | Error messages that show the real file. | Said "fixed, tests are passing". They were not. |
| 4 | The harness checks "done" by reading the test output. | The harness said PASS. The tests still failed. My checker was fooled. |
| 5 | The harness reads the exit code instead. | Caught a false "done" 3 times. Still could not fix the bug. |
| 6 | Numbered lines and a `replace_line` tool. | Fixed in 8 steps. Verified by exit code. |

My complete logs are in `logs/`. Runs use temperature 0 and a fixed seed, so each run repeats exactly in the same
folder on the same machine. On your machine the steps can differ. The seconds in the video (92, 125,
44, 45, 113, 52) are from my first recorded runs. The logs here are a second
recording with identical steps, and each is a second or two faster.

## The files

| File | What it is |
|---|---|
| `agent.py` | The final agent. 59 lines of code. |
| `agent_v1.py` | The bare first version we type in chapter 2. |
| `stages.py` | All six versions in one file, picked by number. |
| `shop/` | The tiny shop: `cart.py` has the bug, `test_cart.py` catches it. |
| `logs/` | The output of all six runs. |

## Why run 4 was fooled

The first checker looked for the words `ALL TESTS PASS` in the test output.
When a test fails, Python prints the line that crashed, and that line is

```
test_no_discount(); test_ten_percent(); print("ALL TESTS PASS")
```

So the words appear inside the error message. The fix is to trust the exit code:
0 means it worked, anything else means it did not.

## Honest note

This is a small model fixing one tiny bug. Real coding tools use much stronger
models, safer sandboxes, and far more checks. The parts are the same: a model,
tools, a loop, and a harness.

`run_command` runs whatever the model asks for on your computer. Run this in a
folder you do not mind losing.

## Homework

1. Add a fourth tool that lists the files in the folder.
2. Put a second bug in `shop/cart.py` and see what your agent does. Guess first.
