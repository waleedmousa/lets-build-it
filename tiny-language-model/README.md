# Runtime Lab #3 · Build a tiny language model from scratch

One file, one public-domain book, six models. Each model is built on the failure of the one before it, and every one gets the same single score.

(This is the long-video version. The 70-line Short lives in [`tiny-llm/`](../tiny-llm/).)

## The six ideas, and where each one lives in `tiny_lm.py`

| Idea | In plain words | In the code |
|---|---|---|
| 1. Tokens | The pieces the text is chopped into. Ours are single characters: 80 different ones | `chars`, `enc`, `dec` |
| 2. Next-token prediction | Give every possible next piece a probability, then pick | every model returns 80 numbers per position |
| 3. Loss | How surprised the model is by real text it has never seen. We print it as "choices" (this is perplexity) | `report()`, `test_loss()` |
| 4. Training | Start with random numbers, measure the loss, nudge every number to lower it, repeat (gradient descent) | model 3, and `fit()` |
| 5. Attention | Every position looks back and picks which earlier pieces matter. Layers of it make a transformer | `Block`, `Tiny` |
| 6. Temperature | How far the model may stray from its favourite guess when it writes | `write(..., temp=...)` |

## Run it

```
pip install torch
python tiny_lm.py
```

About 25 minutes on a laptop CPU (the last model is most of that). No GPU needed. To try it quickly, pass a smaller number of training steps for the last model: `python tiny_lm.py 300`.

## What you should see

The score is "choices": how many characters the model is effectively torn between each time it guesses. Lower is better. It is measured on the last tenth of the book, which no model trains on.

| Model | What it knows | Choices |
|---|---|---|
| 0 | Nothing. Every character equally likely | 80 |
| 1 | Which characters are common | 21.1 |
| 2 | A counted table: what follows each character | 10.5 |
| 3 | The same table, learned by gradient descent instead of counted | 10.5 |
| 4 | A small network (71,888 numbers) that sees the last 8 characters | 4.2 |
| 5 | A tiny transformer (830,288 numbers, 4 layers, 4 heads) that sees the last 128 | 3.8 |

Everything recorded for the video is in [`logs/results.json`](logs/results.json): every score, every sample of writing, the snapshots taken while the transformer trained, the three temperatures, and the honest checks at the end.

## Honest notes

- **Your numbers may differ slightly.** The seed is fixed, but different machines and PyTorch versions do arithmetic in slightly different orders. The first four models should match exactly or to the last decimal; the two neural models may land a little either side.
- **Before training, the transformer scores about 100 choices, worse than knowing nothing (80).** Random numbers have strong opinions. That is real, and it is in the log.
- **It learns spelling and rhythm, not meaning.** About 92 of every 100 words it writes exist in the book, and in 2,000 characters of its writing the longest stretch copied straight from the book was 21 characters. But the sentences do not mean anything.
- **It has started to memorise.** On pages it trained on it scores 2.7 choices; on pages it never saw, 3.8. That gap is overfitting.
- **Scale.** Real language models use the same recipe with pieces of words as tokens, billions of numbers, and vastly more text.

## Your turn

Replace `grimm.txt` with your own text (a few hundred thousand characters works well) and run it again. Then change `temp` in the last section and read the difference.

## The text

`grimm.txt` is Grimms' Fairy Tales in the English translation by Edgar Taylor and Marian Edwardes, which is in the public domain. Only the stories are included.
