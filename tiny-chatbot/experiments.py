"""Every test quoted in the video. Trains the model from tiny_chat.py once, then measures it."""
import random
g = {"__name__": "experiments"}
exec(open("tiny_chat.py").read(), g)
ask, write, text, LETTERS = g["ask"], g["write"], g["text"], g["LETTERS"]

print("\n--- the chat from the video")
for q in ["my name is waleed", "my name is zara", "spell python", "what is 2 plus 3?"]:
    print(f"you: {q}\nbot: {ask(q)}")
for w in ["waleed", "zara", "python"]:
    print(f"'{w}' appears in the training text:", w in text)

rng = random.Random(123)
def new_word():
    while True:
        w = "".join(rng.choice(LETTERS) for _ in range(rng.randint(3, 6)))
        if w not in text:
            return w
names = [new_word() for _ in range(200)]
print("\n--- 200 names it has never seen:", sum(ask(f"my name is {w}") == f"hello {w}!" for w in names), "of 200 right")
words = [new_word() for _ in range(200)]
print("--- 200 words it has never seen:", sum(ask(f"spell {w}") == "-".join(w) for w in words), "of 200 spelled right")
sums = [(a, b) for a in range(10) for b in range(10)]
right = [(a, b) for a, b in sums if ask(f"what is {a} plus {b}?") == str(a + b)]
print("--- all 100 sums:", len(right), "of 100 right. Wrong ones include:", [(a, b, ask(f"what is {a} plus {b}?")) for a, b in sums if (a, b) not in right][:6])

print("\n--- BREAK 1: no stop sign")
for q in ["my name is waleed", "spell cat"]:
    print(repr(write(f"q: {q}\na: ", n=60, stop=None)))
print("\n--- BREAK 2: things it never practised")
for q in ["what is 7 plus 8?", "what is the capital of france?", "who are you?", "hi", "my name is bartholomew", "what is 12 plus 30?"]:
    print(f"you: {q}\nbot: {ask(q)}")
