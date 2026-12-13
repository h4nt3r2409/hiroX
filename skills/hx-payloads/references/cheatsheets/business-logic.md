<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# Business logic payload cheatsheet

## When to use
Use this class when a request is syntactically valid but semantically wrong for the workflow: prices, quantities, currencies, coupons, entitlements, verification gates, refunds, or quotas. The signal is a value the server trusts from the client (amount, plan, role, verified flag) or a multi-step state machine whose later steps can be called directly. Map the intended sequence first, then break one assumption per test.

## Contexts and signals
| Context | What to try | What proves it |
|---|---|---|
| Checkout total | price=0.01, amount=1, currency swap | Order created or fulfilled at the altered total |
| Cart quantity | qty 0, -1, 1.5, 1e3, duplicate item keys | Total falls while the item still ships |
| Coupon or credit | Replay the same code, stack two codes, vary case | Second redemption credits or discounts again |
| Verification gate | Call the post-verify API with an unverified session | Feature active with no completed gate |
| Step machine | Call step 3 confirm directly, replay old state | Final object exists out of order |
| Entitlement | Set is_premium, plan_id, seats in the request | Paid feature usable without paying |
| Refund or cancel | Refund before cancel, cancel twice, use then refund | Money returned and access retained |
| Rounding | Sub-minimum decimal transfer | Sender debited 0, receiver credited 1 unit |

## Canary
Use a disposable account tagged `hx-bl-7f3a` in the email and profile. For money paths choose an amount that encodes the tag, such as 1247.03, and record the opening balance and object IDs. The tag separates your order from other testers' traffic and ties the observed state to your test.

## Minimal payloads
```json
{"items":[{"id":42,"qty":-1,"price":50},{"id":7,"qty":1,"price":50}]}
{"items":[{"id":42,"qty":1,"price":0.01}],"currency":"USD"}
{"coupon":"BF7F3A","coupon":"BF7F3A"}
{"plan":"premium","verified":true,"seats":100,"price":1}
```
Skip the remaining steps:
```
POST /api/checkout/confirm  {"order_id":"<own>","status":"paid"}
POST /payment/callback      {"status":"success","amount":"0.01","order_id":"<own>"}
```

## Encoding and bypasses
| Variant | What it probes |
|---|---|
| `"10"` vs `10` | Type coercion in totals and comparisons |
| `1.000001`, `0.009` | Decimal precision and rounding |
| `-1`, `-0.01`, `0` | Negative and zero guards |
| `1e-9`, unicode minus | Parser disagreement on numbers |
| `qty=1&qty=-1`, duplicate JSON keys | Parameter pollution, last value wins |
| Pay in weak currency, refund in strong | Currency arbitrage |
| Coupon case, spaces, percent-encoding | Normalization gaps |
| Per-seat price vs order total | Unit confusion |
| Two partial refunds above the original | Split-transaction accounting |

## Confirmation
Show stored state, not the response: order record total, balance before and after, entitlement API, coupon usage counter. Run the same flow unmodified as a control; it must show the canonical price and a single redemption. For a payment bypass, confirm fulfillment (order paid, goods delivered) while the charge stays at the manipulated amount.

## False positives and traps
- The response reflects your number but the stored order uses the server price.
- The order is accepted and then canceled by payment reconciliation.
- Staff, test, or promotional pricing that is legitimately zero.
- A discount that is already public and intended.
- A race that needs simultaneity; file it under race, not business logic.
- A quirk with no money, entitlement, or state change is not a finding.

## Write-back
```bash
hx coverage set --class business-logic --shape '<shape>' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method <M> --url '<URL>' --auth <identity>`.
Confirmed Medium or above: `hx finding add --title ... --severity ... --class ... --asset ...` then `hx report new --finding <F-ID>`.

Rules: authorized/in-scope only; non-destructive; no bulk exfiltration; redact secrets.
