# Runtime Lab #6 · I tried to rob my own payment system 5 ways

A tiny shop, written twice. `JuniorShop` is how most of us write a payment system the first time. `SeniorShop` fits five locks. `heist.py` runs the same five robberies on both and prints what was taken.

Everything here is pretend: an invented shop, invented money, and attacks only on the code in this folder.

## The five ideas, and where each one lives in `shop.py`

| Robbery | The hole in `JuniorShop` | The idea | The lock in `SeniorShop` |
|---|---|---|---|
| 1. Change the price | `checkout` uses the price the browser sent | The trust boundary: everything from the customer's side is a wish, not a fact | `checkout` takes only the item and the quantity; the price comes from the shop's own list |
| 2. Ask twice | `refund` pays every time the request arrives | Idempotency: the same request, twice, counts once | `refund` stores the request's key first; a key it has seen pays nothing |
| 3. Two phones | `spend` reads the gift card, then writes it: two steps | Race conditions and atomic steps | `spend` is one database instruction: take the money only if it is there |
| 4. Do nothing | `to_cents` multiplies a decimal by 100 and cuts | Money as whole numbers: floating point is approximate | `to_cents` reads the digits and never touches a decimal |
| 5. Never pay | `bank_says` believes any message that says "paid" | Signatures (HMAC): prove who sent a message and that nobody changed it | `bank_says` checks the signature, and handles each message once |

## Run it

```
python heist.py
```

No installs: only the Python standard library. About one minute. It prints every number used in the video and writes them to `logs/results.json`.

## What you should see

| Robbery | Junior shop | Senior shop |
|---|---|---|
| 1. Price sent as one cent, then a quantity of minus three | Charges 0.01 for a 40.00 lamp; then pays the customer 120.00 | Charges 40.00; refuses minus three |
| 2. One 40.00 refund, requested 25 times | Refunds 1,000.00; cash box at minus 960.00 | Refunds 40.00 once; cash box at zero |
| 3. A 50.00 gift card, two 40.00 purchases at the same instant, 1,000 rounds | Both go through in 499 rounds (see the note) | 0 of 5,000 |
| 4. Every price from 0.01 to 100.00 turned into cents | 573 of 10,000 come out one cent short; 19.99 becomes 1998 | 0 wrong |
| 5. A forged "paid" message | Shipped | Refused; 0 of 100,000 guessed signatures accepted; a real signature on a changed message refused; a real message sent twice is handled once |

**Your number for robbery 3 will be different, and that is the lesson.** It depends on timing. On the same laptop, five runs gave 499, 535, 490, 593 and 520 out of 1,000. An earlier run, made while the laptop was busy with another job, gave 18 (kept in `logs/run_while_laptop_was_busy.txt`). The senior shop gave zero every time.

## Your turn: the sixth hole

One hole is left open in `SeniorShop` on purpose. `refund` refuses the same key twice. What happens if the thief sends a new key every time? Find the lock. (Hint: the shop knows what each order paid.)

## One honest note

This is a teaching shop. A real one sits behind a payment provider, never stores card numbers, and needs many more locks than five. Do not use this code to take real payments.
