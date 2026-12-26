"""Runtime Labs 15 - an MCP server by hand. No SDK: read a line, answer a line. Speaks MCP 2026-07-28 over stdin/stdout."""
import json, sys
import shop

con = shop.connect(); refunds = []

# 1. THE TOOLS: plain functions over the shop from Labs 13 and 14.
def get_product(product_id: int):
    row = con.execute("select name, price from products where id = ?", (product_id,)).fetchone()
    if row is None: raise ValueError(f"no product has id {product_id}. Ids run from 1 to 10000.")
    return f"{row[0]} costs ${row[1]:.2f}"

def units_sold(product_id: int):
    get_product(product_id)
    return f"{con.execute('select coalesce(sum(qty), 0) from orders where product_id = ?', (product_id,)).fetchone()[0]} units sold"

def top_sellers(limit: int):
    if not 1 <= limit <= 20: raise ValueError("limit must be between 1 and 20. Ask again with 20 or fewer.")
    rows = con.execute("select product_id, sum(qty) from orders group by product_id order by 2 desc limit ?", (limit,)).fetchall()
    return ", ".join(f"product-{pid} ({sold} sold)" for pid, sold in rows)

def refund_order(order_id: int):
    refunds.append(order_id); return f"order {order_id} refunded"

# 2. THE MENU: what the model reads. A name, a description, and the shape of the arguments.
def tool(fn, description, **args):
    return {"name": fn.__name__, "description": description,
            "inputSchema": {"type": "object", "properties": {k: {"type": "integer", "description": v} for k, v in args.items()}, "required": list(args)}}

TOOLS = {f.__name__: f for f in (get_product, units_sold, top_sellers, refund_order)}
MENU = [tool(get_product, "Look up one product's name and current price by its id.", product_id="The product id, 1 to 10000"),
        tool(units_sold, "Total units ever sold of one product, by its id.", product_id="The product id, 1 to 10000"),
        tool(top_sellers, "The best-selling products, best first.", limit="How many products to return"),
        tool(refund_order, "Refund one order. This moves money: only when the user asks for a refund.", order_id="The order id to refund")]

# 3. THE THREE QUESTIONS a tools-only server must answer.
def answer(method, params):
    if method == "server/discover": return {"supportedVersions": ["2026-07-28"], "capabilities": {"tools": {}}, "ttlMs": 0, "cacheScope": "private"}
    if method == "tools/list": return {"tools": MENU, "ttlMs": 0, "cacheScope": "private"}
    if method == "tools/call":
        fn = TOOLS.get(params.get("name"))
        try:
            if fn is None: raise ValueError(f"no tool is called {params.get('name')}. The tools are: {', '.join(TOOLS)}.")
            text, failed = fn(**params.get("arguments", {})), False
        except Exception as problem: text, failed = str(problem), True      # the model reads this, so say what to do next
        return {"content": [{"type": "text", "text": text}], "isError": failed}
    raise LookupError(method)

# 4. THE LOOP: one line in, one line out.
def serve():
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg: continue                                        # a notification: nothing to answer
        try: reply = {"result": {**answer(msg["method"], msg.get("params", {})), "resultType": "complete", "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "shop-by-hand", "version": "1"}}}}
        except LookupError: reply = {"error": {"code": -32601, "message": f"Method not found: {msg['method']}"}}
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], **reply}), flush=True)

if __name__ == "__main__": serve()
