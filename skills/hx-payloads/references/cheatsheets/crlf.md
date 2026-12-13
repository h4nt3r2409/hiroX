<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# CRLF injection payload cheatsheet

## When to use
Use this when user input is placed into a response header or a redirect target: `Location`, `Set-Cookie`, `Content-Disposition`, or a custom `X-*` header. The signal is a response that changes when `%0d%0a` is supplied, or a framework that builds headers by string concatenation (Ruby Rack, older Java, PHP `header()`).

## Contexts and signals
| Context | What to try | What proves it |
|---|---|---|
| Redirect parameter | `%0d%0aLocation:%20https://hxc7391.example` | Response contains a second Location or redirects there |
| Header reflection | `%0d%0aX-HXC-Canary:7391` | The raw response carries the new header |
| Cookie value | `%0d%0aSet-Cookie:hxc7391=1` | A second Set-Cookie line appears |
| Filename in download | `file%0d%0aX-HXC:7391.txt` | Injected header in the Content-Disposition response |
| Response body split | `%0d%0a%0d%0a<html>hxc7391</html>` | Body after the split is parsed as HTML |
| HTTP/2 header value | CRLF inside a header value | Second request or response on a reused connection |

## Canary
Use a unique header name and value, for example `X-HXC-Canary:7391` and `hxc7391`, plus a hostname under your control such as `hxc7391.example`. The canary must be impossible to confuse with ordinary page content, and the proof is the raw byte layout of the response, not a rendered screenshot.

## Minimal payloads
```
%0d%0aX-HXC-Canary:7391
%0d%0aSet-Cookie:hxc7391=1;Path=/
%0d%0aLocation:%20https://hxc7391.example
%0aX-HXC-Canary:7391
%0d%0a%0d%0a<html>hxc7391</html>
```

## Encoding and bypasses
- Try `%0d%0a`, bare `%0a`, bare `%0d`, and double-encoded `%250d%250a`.
- Try literal CR and LF in the header value when you can send raw bytes.
- Characters that some parsers strip down to CR or LF: `嘊` (U+560A) and `嘍` (U+560D).
- Encode the leading CRLF but leave the header name plain: `%0d%0aX-HXC...`; some filters match only encoded names.
- Split across parameters or use a redirect parameter that is decoded twice.
- HTTP/2: CRLF in a header value can split a request when the edge downgrades to HTTP/1.1.

## Confirmation
The proof is a raw response containing the injected header or a second response body, captured with a client that does not normalize headers (`curl -i`, Burp, a raw socket). The control is the same request with the CRLF sequence percent-encoded one extra time or removed; it must show the value reflected only inside the existing header or body. A status code or a location change alone is not enough. If the injected `Location` is honored, confirm the browser actually navigates to the canary host.

## False positives and traps
- A value reflected in the body while the header stays encoded is not splitting.
- Double encoding often survives as `%250d%250a` text; decode the raw response before claiming success.
- A WAF 400 or 403 means the payload was blocked, not accepted.
- Browsers and proxies may silently strip bare LF; verify with a raw client.
- An open redirect without a new header is not CRLF injection.
- Do not claim cache poisoning unless a second client receives the cached poisoned response.

## Write-back
```
hx coverage set --class crlf --shape 'location-header-injection' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method GET --url '<url>' --auth <identity>`. Confirmed Medium or above: `hx finding add --title '<title>' --severity <sev> --class crlf --asset <asset>` then `hx report new --finding <F-ID>`.
