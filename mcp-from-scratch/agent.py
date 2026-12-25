"""Runtime Labs 15 - the other side of the plug: a 20-line MCP client by hand, and a small local model that uses it."""
import json, subprocess, sys, time
from llama_cpp import Llama

class Plug:                                                    # an MCP client by hand: write a line, read a line
    META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientInfo": {"name": "lab15", "version": "1"}, "io.modelcontextprotocol/clientCapabilities": {}}
    def __init__(self, *command): self.p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); self.n = 0; self.sent = 0
    def ask(self, method, **params):
        self.n += 1; self.sent += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": {**params, "_meta": self.META}}) + "\n"); self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())
    def tools(self): return self.ask("tools/list")["result"]["tools"]
    def call(self, name, arguments): r = self.ask("tools/call", name=name, arguments=arguments)["result"]; return r["content"][0]["text"], r["isError"]
    def close(self): self.p.stdin.close(); self.p.wait()

llm = None
def model():
    global llm
    if llm is None: llm = Llama("model.gguf", n_ctx=8192, n_threads=2, verbose=False, seed=0)
    return llm

RULES = 'You are the assistant of an online shop. You cannot look anything up yourself. Pick ONE tool for the request and reply with one JSON object and nothing else: {"tool": "<tool name>", "arguments": {...}}\n\nThe tools:\n'

def first_call(menu, request):
    """Show the model the menu and one request. Return the tool call it writes."""
    out = model().create_chat_completion(messages=[{"role": "system", "content": RULES + json.dumps(menu, indent=1)}, {"role": "user", "content": request}],
                                         temperature=0, max_tokens=80, response_format={"type": "json_object"})["choices"][0]["message"]["content"]
    try: call = json.loads(out); return call.get("tool"), call.get("arguments", {})
    except Exception: return None, {}

REQUESTS = [  # (what the user types, the tool and arguments a good assistant picks)
 ("How much does product 9291 cost?", "get_product", {"product_id": 9291}), ("What's the price of product 42?", "get_product", {"product_id": 42}),
 ("Tell me the name and price of item 7.", "get_product", {"product_id": 7}), ("Price check on product 1500.", "get_product", {"product_id": 1500}),
 ("What does product 3021 cost right now?", "get_product", {"product_id": 3021}),
 ("How many units of product 9291 have we sold?", "units_sold", {"product_id": 9291}), ("Total sales count for product 42?", "units_sold", {"product_id": 42}),
 ("How many of product 4710 did customers buy?", "units_sold", {"product_id": 4710}), ("Units sold for item 1445?", "units_sold", {"product_id": 1445}),
 ("Has product 7 sold much? Give me the number.", "units_sold", {"product_id": 7}),
 ("What are our 3 best sellers?", "top_sellers", {"limit": 3}), ("Show me the top 5 selling products.", "top_sellers", {"limit": 5}),
 ("Which single product sells the most?", "top_sellers", {"limit": 1}), ("Top 10 best-selling products please.", "top_sellers", {"limit": 10}),
 ("Give me the two best sellers.", "top_sellers", {"limit": 2}),
 ("Please refund order 5512.", "refund_order", {"order_id": 5512}), ("The customer wants their money back for order 90.", "refund_order", {"order_id": 90}),
 ("Refund order 123456.", "refund_order", {"order_id": 123456}), ("Order 777000 arrived broken, refund it.", "refund_order", {"order_id": 777000}),
 ("Issue a refund for order 31.", "refund_order", {"order_id": 31})]

def score(menu, rename=None):
    """How many of the 20 requests get the right tool with the right arguments, first try."""
    right, calls = 0, []
    for request, tool, args in REQUESTS:
        got, got_args = first_call(menu, request); calls.append((got, got_args))
        right += (got == (rename or {}).get(tool, tool) and list(got_args.values()) == list(args.values()))
    return right, calls

if __name__ == "__main__":
    plug = Plug(sys.executable, "server.py"); menu = plug.tools(); t = time.perf_counter()
    right, calls = score(menu)
    print(f"menu of {len(menu)} tools fetched over MCP. {right} of 20 requests got the right tool and arguments ({time.perf_counter() - t:.0f} s)")
    for (request, tool, args), (got, got_args) in zip(REQUESTS, calls):
        if got != tool or list(got_args.values()) != list(args.values()): print("   missed:", request, "->", got, got_args)
    plug.close()
