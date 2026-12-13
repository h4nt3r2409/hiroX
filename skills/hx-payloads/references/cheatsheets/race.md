<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# Race condition payload cheatsheet

## When to use
Use this class when an action is limited to once per user, once per code, or one debit per balance, and the server enforces it with a read followed by a later write. Signals include client-side button disabling, separate check and update queries, rate limits counted after the action, and non-idempotent success paths. Sequential retries being rejected while a parallel burst returns two successes is the strongest hint.

## Contexts and signals
| Context | What to try | What proves it |
|---|---|---|
| Coupon or gift card | 20 identical redemptions in one window | Balance credited more than once |
| Vote or like | Parallel votes from one account | Count rises by more than one |
| Invite or signup quota | Parallel accepts of the last slot | More accounts than the limit |
| Withdrawal or transfer | Concurrent withdrawals equal to balance | Both settle and balance goes negative |
| OTP or PIN check | Burst of guesses before the counter updates | More than the allowed attempts |
| Email verify or change | Register plus blank-token confirm together | Account verified without the mailbox |
| Resource limits | Parallel create on a free tier | Objects beyond the plan cap |

## Canary
Pick an object with a known pre-state: a gift card with a known face value, a wallet with a recorded balance, or an invite with one slot left. Record the exact balance and counter, include a unique idempotency value in the batch, and measure the post-test delta. The delta is the proof, not the response text.

## Minimal payloads
Turbo Intruder, HTTP/2 single packet:
```python
def queueRequests(target, wordlists):
    engine = RequestEngine(endpoint=target.endpoint,
                           concurrentConnections=1,
                           engine=Engine.BURP2)
    for i in range(20):
        engine.queue(target.req, gate='race1')
    engine.openGate('race1')
```
Shell burst:
```bash
for i in $(seq 1 15); do
  curl -s -o /dev/null -w "%{http_code}\n" -X POST "$URL" \
    -H "Cookie: session=$SESSION" -d 'code=GIFT42' &
done; wait
```
Python:
```python
await asyncio.gather(*[session.post(url, json=payload) for _ in range(20)])
```
Burp Repeater: duplicate the request 20 times, make a group, send the group in parallel over HTTP/2.

## Encoding and bypasses
- Single packet is the default: buffer all requests and release the final bytes in one TCP write.
- Last-byte sync: queue every request minus its last byte, then open the gate.
- Multi-endpoint: one request changes state and a second consumes it in the same window.
- HTTP/1.1 only: parallel connections widen the window and lower reliability.
- Unique constraints may fire after both requests pass the check; verify whether both effects persist.
- In-process locks do not span multiple backends; route across nodes if the target is load balanced.
- Rate-limit counters may be read stale; fire the batch inside one refresh period.
- Keep the batch small enough to stay in one packet when bodies are near the MTU.

## Confirmation
Prove duplicated state: one debit but two credits, two votes, two orders fulfilled from one card. Report the pre-state, the exact batch, and the post-state. Control: run the action once, sequentially, and show the normal single effect. Repeat the winning batch three to five times and report the success rate; a single lucky response is not enough.

## False positives and traps
- Proxy or CDN retries replay the request and duplicate logs without duplicating state.
- Optimistic UI counts that reconcile to one server-side value.
- One anomalous 200 in an unsynchronized loop is noise.
- Two accounts hitting a quota is not a race.
- The race lost by a database constraint that rolled back both writes.
- Header rotation around an IP rate limit is a rate-limit bypass, not a race.

## Write-back
```bash
hx coverage set --class race --shape '<shape>' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method <M> --url '<URL>' --auth <identity>`.
Confirmed Medium or above: `hx finding add --title ... --severity ... --class ... --asset ...` then `hx report new --finding <F-ID>`.

Rules: authorized/in-scope only; non-destructive; no bulk exfiltration; redact secrets.
