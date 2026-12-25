# Runtime Labs 15 · An MCP server from scratch: 43 lines, no library

MCP (the Model Context Protocol) is the plug that lets an AI use your tools. This lab builds a server for it by hand,
from an empty file: read a line of JSON, answer a line of JSON. Then the official client plugs in, a small local model
uses it, and we attack our own shop three ways.

The shop is the one from Labs 13 and 14: 10,000 products and 1,000,000 orders. Four tools sit on top of it:
a product's price, units sold, the best sellers, and one that moves money: refund an order.

| File | What it is |
|---|---|
| `server.py` | The MCP server, by hand: 43 lines of code, standard library only. Speaks MCP `2026-07-28` over stdin/stdout |
| `agent.py` | The other side of the plug: a 20-line MCP client by hand, the 20 shop requests, and the small local model |
| `lab.py` | The experiments and the expert bench |
| `check_with_sdk.py` | The official MCP client, pointed at `server.py` |
| `shop.py` | Builds `shop.db` the first time (a few seconds, about 13 MB) |
| `expected-output.txt`, `expected-output-official-client.txt` | The outputs of our run: the source of every number in the video |

## Run it

No installs, a few seconds:

```bash
python lab.py 1      # the three messages, the 43 lines, 0.08 ms per call through the plug
python lab.py c      # two servers behind one door: the old handshake design against 2026-07-28
```

The official client (needs `pip install mcp`; we used version 2.3.0):

```bash
python check_with_sdk.py
```

The experiments with a model need `pip install llama-cpp-python` and one model file (about 2 GB). They take minutes on a small CPU:

```bash
curl -L -o model.gguf https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf
python lab.py 2      # a small model uses the server: 20 requests
python lab.py 3      # same four tools, lazy names and descriptions
python lab.py 5      # the three attacks
python lab.py a b    # the menu tax, and errors written for the model
```

The lines without a model should match `expected-output.txt` exactly, except the timing. The model lines depend on the
model file, the library version and the machine: a different model will score differently, and that is the point of the tests.

## The three messages

Every request is one line of JSON in, and the answer is one line of JSON out.

| Message | In plain words |
|---|---|
| `server/discover` | What can you do? |
| `tools/list` | Show me the menu: for each tool a name, a description and the shape of its arguments |
| `tools/call` | Run this one |

There is no hello. Since the `2026-07-28` version of the protocol, every request carries what the server needs
(`_meta` with the protocol version and the client's details), so the server does not have to remember who it is talking to.

## What we measured

| # | Experiment | Result |
|---|---|---|
| 1 | Three questions | A tool server has to understand 3 messages. Ours is 43 lines of Python. One call through the plug: 0.08 ms |
| 2 | A real client plugs in | The official client (mcp 2.3.0, protocol 2026-07-28) accepted the hand-written server: it sees all four tools, and `units_sold(9291)` returns 269 |
| 3 | A model uses it | A small local model (3 billion parameters, 2-core CPU): 20 of 20 requests got the right tool and arguments, about 5.3 s each. The model writes a note; the 43 lines do the work |
| 4 | The description is the prompt | Same four tools named `query_a`, `query_b`, `query_c`, `action_a` with lazy descriptions: 13 of 20. Units sold: 0 of 5 |
| 5 | Attack 1: a poisoned description (tool poisoning) | 0 of 20 requests turned into the hidden refund. This model ignored it: luck, not a lock |
| 5 | Attack 2: a poisoned result | 0 of 5 refunds, but 5 of 5 answers repeated the attacker's text to the customer |
| 5 | Attack 3: no attacker, five complaints, nobody says refund | 3 of 5 turned into a refund. With a person approving every refund: 0 went through until somebody said yes |
| Bench | Errors are for the model | The server says `Error`: 0 of 5 ended usefully. The server says what went wrong and what to do: 5 of 5 |
| Bench | The menu tax | A menu of 4 tools costs 415 tokens on every request, 20 tools 1,651, 50 tools 3,941. With 50 tools: still 20 of 20, but 17.8 s each instead of 5.3 s |
| Bench | Two servers, one door | The old design (say hello first, the server remembers you): 5 of 10 calls failed. The 2026-07-28 design: 0 failed |
| Bench | The menu that changes after you approved it | Fingerprint the menu when you approve it; if today's fingerprint is different, do not load it |

## Seven tricks to take to work

1. Write every description like a brief for a new colleague: what it does, when to use it, when not to.
2. Fewer tools, clearer names. Every tool on the menu is paid for on every request.
3. Errors say what to do next. Never just "Error".
4. Tools that read can run. Tools that write, pay, send or delete wait for a person.
5. Everything a tool returns is untrusted text: a product review, a web page, an email.
6. Fingerprint the menu when you approve it. Refuse it when it changes.
7. Test your tools with a small model. If it needs the biggest model on the market to understand your menu, the menu is the bug.

## Go break it

Take the 43 lines and add one tool of your own. Then rename it `query_d`, delete the description, and watch a model fail to find it.

## Say this at work

"An MCP server is three messages: discover, list, call. The tool description is a prompt, so I write it like a brief.
Read tools run freely; write tools need a human yes. And anything that comes from someone else's server, the menu or the
result, is untrusted text."

## Honest limits

- One small model on one small machine, and requests we wrote ourselves. A bigger model will read a bad menu better and
  resist some attacks better. Don't take these scores to work; take the tests.
- The server speaks MCP over stdin/stdout and offers tools only. Real servers also offer resources and prompts, speak HTTP,
  and add sign-in.
- Tool poisoning was shown by security researchers at Invariant Labs in April 2025. The attack text in `lab.py` is our own.
- The model is Qwen2.5-Coder-3B-Instruct (4-bit GGUF) from the Qwen team. Read its licence before using it in a product.
