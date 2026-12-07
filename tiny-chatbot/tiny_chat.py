import random, torch, torch.nn as nn

# 1. DATA: 20,000 tiny conversations. Three skills: greet, spell, add.
random.seed(0)
LETTERS = "abcdefghijklmnopqrstuvwxyz"

def word():
    return "".join(random.choice(LETTERS) for _ in range(random.randint(3, 6)))

def talk():
    skill = random.randrange(3)
    if skill == 0:
        name = word()
        return f"q: my name is {name}\na: hello {name}!\n"
    if skill == 1:
        w = word()
        return f"q: spell {w}\na: {'-'.join(w)}\n"
    a, b = random.randrange(10), random.randrange(10)
    return f"q: what is {a} plus {b}?\na: {a + b}\n"

text = "".join(talk() for _ in range(20000))
print(len(text), "letters. The first chat:", repr(text[:31]))

# 2. TOKENS: every letter becomes a number (same as episode 10)
chars = sorted(set(text))
data = torch.tensor([chars.index(c) for c in text])
print(len(chars), "tokens")

# 3. MODEL: the same tiny brain as episode 10. Not one line changed.
CTX, DIM = 48, 96
no_peeking = nn.Transformer.generate_square_subsequent_mask

class TinyLLM(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(len(chars), DIM)
        self.pos = nn.Embedding(CTX, DIM)
        block = nn.TransformerEncoderLayer(
            DIM, 4, DIM * 4, dropout=0.0,
            batch_first=True, norm_first=True)
        self.blocks = nn.TransformerEncoder(
            block, 3, enable_nested_tensor=False)
        self.out = nn.Linear(DIM, len(chars))

    def forward(self, x):
        h = self.tok(x)
        n = x.shape[1]
        h = h + self.pos(torch.arange(n))
        h = self.blocks(h, mask=no_peeking(n))
        return self.out(h)

torch.manual_seed(0)
model = TinyLLM()
print(sum(p.numel() for p in model.parameters()), "dials")

# 4. WRITING: guess a letter, add it, guess again... until the STOP SIGN
@torch.no_grad()
def write(start, n=60, stop="\n"):
    ids = [chars.index(c) for c in start]
    reply = ""
    for _ in range(n):
        scores = model(torch.tensor([ids[-CTX:]]))[0, -1]
        letter = chars[scores.argmax().item()]      # its top guess
        if letter == stop:
            break
        ids.append(chars.index(letter))
        reply += letter
    return reply

def ask(question):
    return write(f"q: {question}\na: ")

print("untrained:", repr(ask("my name is sam")))

# 5. TRAINING: guess, measure how wrong, nudge every dial (same as episode 10)
opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
for step in range(2001):
    i = torch.randint(len(data) - CTX - 1, (32,))
    x = torch.stack([data[j:j + CTX] for j in i])
    y = torch.stack([data[j + 1:j + CTX + 1] for j in i])
    loss = nn.functional.cross_entropy(
        model(x).flatten(0, 1), y.flatten())
    opt.zero_grad(); loss.backward(); opt.step()
    if step % 500 == 0:
        print(step, round(loss.item(), 2), repr(ask("my name is sam")))

# 6. CHAT: your line goes in as "q:", the model writes the "a:"
if __name__ == "__main__":
    print("type: my name is ...  |  spell ...  |  what is 2 plus 3?")
    while True:
        you = "".join(c for c in input("you: ").lower() if c in chars)
        print("bot:", ask(you))
