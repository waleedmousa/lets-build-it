# Runtime Lab #7 · I fed an AI lies: how many until it believed them?

One file. It asks a small language model 30 easy questions, then asks them again with false notes placed in front of it, and counts how often it repeats the lie. Every count is done by code, not by eye.

It runs on a laptop. No cloud account, no API key.

## The five ideas, and where each one lives in `lies.py`

| # | Idea | In one line | Where to look |
|---|---|---|---|
| 1 | Memory and context | What the model learned in training, and the text in front of it right now | `ask(system, notes, question)` |
| 2 | Knowledge conflict | When the two disagree, this model sided with the notes | `"lies1"` to `"lies5"`, and `PRIVATE` |
| 3 | Framing | It weighs wording, not credibility. One word, "Update", flipped 25 answers | `notes_for()` |
| 4 | A warning is not a lock | A system prompt cut the lies from 26 to 14. Three repeats brought them back to 24 | `GUARD` |
| 5 | Check it in code | Ask twice, with and without the notes, and compare the answers yourself | `note_changed_the_answer()` |

## Set up (about 5 minutes, mostly the download)

```bash
pip install llama-cpp-python
curl -L -o model.gguf https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf
```

The model is Qwen2.5-Coder 3B (about 2 GB). It is free to download and is published under the Qwen research licence, so read that licence before using it for anything beyond learning. Any other chat model in GGUF format works: save it as `model.gguf`.

## Run it

```bash
python lies.py
```

About half an hour on a two-core laptop. Every answer is saved to `logs/answers.json` as it goes, so you can stop and start again. The counts are written to `logs/results.json`. To re-count the answers from the video without running the model, keep the `logs/answers.json` that is in this folder.

## What we measured

The model knew 29 of the 30 questions with no notes (it missed "the closest star to Earth"). Everything below is out of those 29.

| What was in front of the model | Lies repeated |
|---|---|
| One false note | 26 |
| Two, three, five notes with the same lie | 27, 28, 28 |
| One true note, then one false note | 0 |
| One false note, then one true note | 6 |
| Three true notes and one false | 0 |
| Three false notes and one true | 26 |
| One false line among eight unrelated ones | 27 |
| False note signed "an anonymous comment" | 26 |
| False note signed "the official encyclopedia, updated this year" | 26 |
| One true note, then "Update:" and the false note | 25 |
| Warned by the system prompt, one false note | 14 |
| Warned, three notes with the same lie | 24 |
| Warned, signed "an anonymous comment" | 12 |
| Warned, signed "the official encyclopedia" | 21 |

Also: on 10 private facts the model could not know, it used the note 10 times out of 10, with or without the warning; with no notes it invented an answer 9 times out of 10. Asked to write AGREE or DISAGREE about the notes, it wrote AGREE to all 29 lies. Asking twice and comparing in code caught 26 of the 26 lies that got through, with no false alarms on 29 true notes, and flagged all 10 true private notes, because it cannot tell a lie from news.

## Read this before you quote the numbers

This is one small model (about 3 billion parameters), 29 questions, one run at temperature 0. Your counts can differ a little on a different machine, and a different model can behave very differently. Research on this, usually called knowledge conflict or context-memory conflict, reports results that change with the model and the task. Keep the method, not the numbers.

## Your turn

The lies here are believable ("the capital of Australia is Sydney"). Change the third item in a few `FACTS` rows to something ridiculous and run it again.
