# Runtime Lab #5 · I deleted an AI's brain, one piece at a time

Switch off the attention heads of a real language model (GPT-2, the small open one from 2019) and measure what breaks: one head at a time, one floor at a time, and then for good.

## The five ideas, and where each one lives in the code

| Idea | In plain words | In the code |
|---|---|---|
| 1. Layers and attention heads | 12 layers ("floors"), 12 heads on each: 144 small units that look back and pick which earlier words matter | `L, H = 12, 12` |
| 2. Ablation | Remove one part, change nothing else, measure the difference | `cut()`: sets one head's 64 numbers to zero |
| 3. Redundancy | Many parts can cover for each other | experiment 1 and 2 in `head_surgery.py` |
| 4. Specialisation | A few parts do one job, and a few hold everything up | experiment 4, and `specialists.py` |
| 5. Pruning | Remove what is not needed, least important first | experiment 3 |

The score is "choices" (perplexity): how many words the model is effectively torn between at each step. Lower is better.

## Run it

```
pip install torch transformers
python head_surgery.py      # about 40 minutes on a laptop CPU
python specialists.py       # about 5 minutes, needs the results of the first
python rank_order.py        # about 5 minutes, saves the pruning order
```

You need a text file called `our_text.txt` next to the scripts (see "The text" below).

## What we measured (all in `logs/results.json`)

- **Healthy:** 46.7 choices.
- **One head at a time (144 runs):** 90 heads change the score by less than 1%. 11 make it slightly better. 12 make it more than 5% worse. Two heads in the first layer each make it more than five times worse (to about 267).
- **One whole layer at a time:** the ten middle layers each stay under 50. The last layer: 59.1. The first layer: 84.3. So removing all twelve heads of the first layer (84) does less damage than removing one of its heads (267).
- **Removing for good, least important first:** 12 gone: 46.8. 28 gone: still within 10%. 72 gone (half): 99.2. 96 gone: 165.9. 108 gone: 438.3. All 144: 588.
- **Random order instead:** in one of three random orders the first 12 cuts alone gave 250.
- **A specialist job (copying a repeated list of 30 random tokens):** healthy 97.9%. Four chosen "quiet" heads off: 75.0%. Four random quiet heads off: 97.1%.

## Honest notes

- **Zero is a blunt scalpel.** Setting a head's output to zero is the simplest kind of ablation. Researchers often replace a head with its average output instead, which is gentler. Some of the damage we measure, especially in the first layer, comes from the scalpel.
- **"Removing one head is worse than removing the floor" is a measurement. Our explanation is not.** In the video we say the layers above cope with silence better than with a lopsided signal. That is a reading, not a proof.
- **The four specialist heads were found by searching for them** (a greedy search among the 24 quiet heads that hurt copying most). They are not "the" copying heads, and removing them also made normal text 18% worse.
- **The pruning order is ranked on half the text and measured on the other half.**
- **Counting.** The video counts layers and heads from 1. The code counts from 0, so "layer 6, head 1" in the video is `(5, 0)` here.
- **One model, one text, one run.** A different text will give different numbers and probably a slightly different map.

## The text

We measured on the voiceover scripts of our own Runtime Lab #1 and #2, because GPT-2 (2019) cannot have seen them. That file is not published here. Put any text of your own in `our_text.txt` (at least 6,000 tokens, about 4,500 words). Your numbers will differ from ours; the shape of the results should not.

## Your turn

Change the three sentences in `PROMPTS`. Then cut, and listen.
