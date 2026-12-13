<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# HTTP request smuggling payload cheatsheet

## When to use
Use this when at least two HTTP processing layers sit in front of the app: CDN to origin, load balancer to app, or reverse proxy to backend. Signals include HTTP/2 ingress with an HTTP/1.1 origin, legacy HAProxy, F5, Citrix ADC, AWS ALB chains, and timing delays of roughly 5 to 10 seconds on a probe that leaves the backend waiting. Fingerprint the front end first; modern Nginx, Caddy, and Envoy reject CL plus TE outright.

## Contexts and signals
| Context | What to try | What proves it |
|---|---|---|
| CL.TE front end | `CL` plus `TE: chunked`, body starts `0` | Delayed response, then smuggled request effect |
| TE.CL front end | `TE: chunked` plus a small `CL` | Chunk body is parsed as a second request |
| TE obfuscation | `Transfer-Encoding: xchunked`, space before colon | One hop ignores TE, the other honors it |
| H2 downgrade | `H2.TE` via CRLF in a header value | Origin sees a second request on the reused connection |
| H2.CL | hidden `content-length` in an h2 request | Origin splits the body differently |
| Client-side desync | `POST` whose body is a full request | Victim browser and server disagree on request count |

## Canary
Use a harmless unique path such as `/hxc7391` and a unique header on the smuggled request. In a timing probe, establish a baseline on the same socket and use a delay of at least 5 seconds; repeat it. Never use a live user's traffic or a shared production queue for proof. For any effect, the canary must appear in a response to a request you did not send.

## Minimal payloads
CL.TE:
```
POST / HTTP/1.1
Host: target.example
Content-Length: 13
Transfer-Encoding: chunked

0

SMUGGLED
```
TE.CL:
```
POST / HTTP/1.1
Host: target.example
Content-Length: 3
Transfer-Encoding: chunked

8
SMUGGLED
0
```
TE.TE header variations:
```
Transfer-Encoding: xchunked
Transfer-Encoding : chunked
Transfer-Encoding: chunked
Transfer-Encoding: x
Transfer-Encoding:<tab>chunked
```

## Encoding and bypasses
- Obfuscate TE with mixed case, a leading space, a tab after the colon, or a duplicate `Transfer-Encoding` header.
- Duplicate `Content-Length` with different values; some pairs accept the first, others the last.
- Smuggle on a reused connection and vary the method (`GET`, `HEAD`) to change response pairing.
- H2: inject `transfer-encoding` or `content-length` inside a header value when the edge translates h2 to HTTP/1.1.
- Try HTTP/2 request splitting via CRLF in a header value against the connection-reuse path.
- Use a raw client or Burp HTTP Request Smuggler; curl and browser clients often normalize the ambiguity away.

## Confirmation
The smuggled effect must land on a request issued by a different client or session: the next request on the shared connection receives your canary body, your injected header, or an admin-only response. Control: send the same ambiguous request without the smuggled prefix and show the normal response. A timing delta alone is parser disagreement, not exploitable smuggling. Use your own second session or a controlled test endpoint; never poison real users.

## False positives and traps
- A 5 second delay can be ordinary backend latency; measure a clean baseline on the same path.
- A 400 from the front end means the request was rejected, not split.
- Your own follow-up request succeeding does not prove cross-client impact.
- Modern Nginx, Caddy, and Envoy commonly kill classic CL.TE; check the front end before investing.
- The TE header may be stripped by the edge, leaving no disagreement.
- Timing-only results are not a vulnerability report; do not run queue-poisoning or DoS proof against production users.

## Write-back
```
hx coverage set --class smuggling --shape 'clte-probe' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method POST --url '<url>' --auth <identity>`. Confirmed Medium or above: `hx finding add --title '<title>' --severity <sev> --class smuggling --asset <asset>` then `hx report new --finding <F-ID>`.
