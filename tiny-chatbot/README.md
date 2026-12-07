# Let's Build It 20 · Tiny LLM, part 2: teach it to chat

In episode 10 we built a tiny LLM that could write ([`../tiny-llm/`](../tiny-llm/)).
This one talks back. Same five blocks, 78 lines, trained on your laptop in about a minute.
The model block is copied from episode 10 without changing a line.

## Run it

You need Python 3.9 or newer.

```bash
pip install torch
python tiny_chat.py
```

Training prints this, then waits for you to type:

```
587058 letters. The first chat: 'q: spell biqpmz\na: b-i-q-p-m-z\n'
42 tokens
348234 dials
untrained: 'qoeyyd9kexl!9brpr!9frt03r!rn3f?un3f?unjonjonjunjjjjjjjjjjjjj'
0 4.24 'h    -  '
500 0.69 'hello sam!'
1000 0.66 'hello sam!'
1500 0.59 'hello sam!'
2000 0.68 'hello sam!'
type: my name is ...  |  spell ...  |  what is 2 plus 3?
```

Then try `my name is zara` and `spell python`. Neither word is in the training text:
it practised on random letters only.

## What changed since episode 10

| Block | Change |
|---|---|
| 1. Data | New. 20,000 tiny conversations made by a few lines of code: a `q:` line and an `a:` line. Three skills: greet a name, spell a word, add two numbers. |
| 2. Tokens | Copied. |
| 3. Model | Copied. Not one line changed. |
| 4. Writing | One new idea: a stop sign. When the model writes a new line, it stops. |
| 5. Training | Same loop: guess, measure, nudge. |
| 6. Chat | New. Your line goes in as `q:`, the answer line is started with `a:`, and the model finishes it. |

## Every test from the video

```bash
python experiments.py
```

It trains once, then measures. Numbers change a little from machine to machine:

| Test | Mac Studio (the video) | 2-core cloud CPU |
|---|---|---|
| 200 brand-new names greeted right | 186 | 182 |
| 200 brand-new words spelled right | 179 | 173 |
| All 100 sums right | 93 | 83 |

## Break it

**1. Take away the stop sign.** `experiments.py` calls `write(..., stop=None)`. Ask it to
spell cat: it answers, then invents a visitor, greets them, and invents another one.
It is chatting with itself. That is why every chatbot needs a stop sign.

**2. Ask what it never practised.** The capital of France gets a greeting for a made-up
name. A long name comes back stretched ("barthololololo..."). Some sums come out wrong:
it is not calculating, it is guessing what usually comes next.

## Homework

Teach it a fourth skill: shout a word back in capitals (`q: shout hello` → `a: HELLO`).
It takes four new lines in block 1. Mine got 86 of 100 new words right.

## Honest notes

- Real chatbots use the same trick: special markers for each turn, a stop signal, and
  mountains of real conversations.
- For maths they get tools, like the agent in episode 18 ([`../tiny-agent/`](../tiny-agent/)).
- 348,234 dials is tiny. It learned to copy letters, not to understand names.

Video: Runtime Explained on YouTube, playlist "Let's Build It".
