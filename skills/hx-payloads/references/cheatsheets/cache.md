<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# Cache poisoning and deception payload cheatsheet

## When to use
Use this when responses carry cache signals (`X-Cache`, `CF-Cache-Status`, `Age`, `Via`) or when a CDN sits in front of a dynamic app. Two goals: poison a shared response so other users receive attacker content, or deceive the cache into storing a victim's private response under a static-looking URL. Password-reset host reflection is the simplest first check.

## Contexts and signals
| Context | What to try | What proves it |
|---|---|---|
| Unkeyed header reflected | `X-Forwarded-Host: hxc7391.example` | Second client receives the canary |
| Static suffix on dynamic path | `/account/profile.hxc7391.css` | Authenticated HTML cached and served unauthenticated |
| Delimiter mismatch | `/settings/profile;.hxc7391.js` | Origin serves profile, cache keys the suffix |
| Path normalization gap | `/wcd/..%2fprofile` | Cache and origin resolve different paths |
| Error response cached | malformed forwarded host on an asset URL | Clean request later returns the error |
| Origin reflected to CORS | `Origin: https://hxc7391.example` | Cached `Access-Control-Allow-Origin` for the canary |

## Canary
Use a unique cache-buster query value such as `hxc7391` on a fresh key so you never poison the real shared entry while testing. Use a canary hostname you control and a unique marker string in a test account profile. Confirm cache state with `Age` and `X-Cache` before and after, and verify every claim from a second client with no poison headers and no session.

## Minimal payloads
```
GET /?hxc7391=1 HTTP/1.1
Host: target.example
X-Forwarded-Host: hxc7391.example
```
```
GET /account/profile.hxc7391.css HTTP/1.1
Host: target.example
Cookie: <victim test session>
```
```
GET /settings/profile;.hxc7391.js
GET /wcd/..%2fprofile
```

## Encoding and bypasses
- Alternative host headers: `X-Host`, `X-Forwarded-Server`, `X-HTTP-Host-Override`, `Forwarded: host=...`, `X-Original-URL`, `X-Rewrite-URL`.
- Case and encoding variants: `x-forwarded-host`, `X-Forwarded-Host: hxc7391%2eexample`.
- Use a unique query buster instead of `Cache-Control: no-cache`; RFC caching treats that as revalidation, not skip-storage.
- Delimiter list for WCD: `;`, `.css`, `.js`, `.jpg`, `%2f`, `..%2f`, `%2e%2e/`, and encoded nulls where the origin truncates.
- Try HTTP parameter pollution and fat GET bodies when the cache key includes the query string.
- Cloudflare caches by extension: obscure extensions such as `.avif` have bypassed its deception armor.

## Confirmation
For poisoning, a separate client with no attacker headers receives the canary in the body or headers while `Age` is nonzero or `X-Cache` is `HIT`. For deception, a second unauthenticated client fetching the victim's URL receives the victim's authenticated content, demonstrated with a marker placed in the test account profile. The control is the same URL before the poison or without the victim session: it must not contain the canary. One request from your own browser seeing the change is self-cache, not a finding.

## False positives and traps
- Only your own client sees the effect; the shared cache was never touched.
- The header is reflected but `Cache-Control` or `Vary` prevents storage; check the second client.
- The edge strips the poison header before the origin, so nothing is cached.
- A cache buster keeps the poison on a throwaway key and never reaches the victim URL.
- Authenticated WCD requires the victim to actually request the URL; use two of your own test accounts.
- A 200 or a header change is not proof; the body differential is.

## Write-back
```
hx coverage set --class cache --shape 'unkeyed-header' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method GET --url '<url>' --auth <identity>`. Confirmed Medium or above: `hx finding add --title '<title>' --severity <sev> --class cache --asset <asset>` then `hx report new --finding <F-ID>`.
