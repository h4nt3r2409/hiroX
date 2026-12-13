<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# GraphQL payload cheatsheet

## When to use
Use this when a JSON API accepts a `query` field, a JS bundle mentions Apollo, Relay, or `gql`, or `__typename` appears in traffic. Introspection is recon, not impact: the goal is to find a field, mutation, or node resolver that returns another tenant's data or performs an action the caller should not be allowed to take.

## Contexts and signals
| Context | What to try | What proves it |
|---|---|---|
| Endpoint discovery | `/graphql`, `/api/graphql`, `/v1/graphql`, `/gql` | A valid `{ __typename }` response |
| Introspection open | `{ __schema { types { name } } }` | Full type and field map returned |
| Introspection blocked | invalid field probe `{ hxc7391 }` | "Did you mean" suggestion leaks names |
| Node or global ID | base64 decode the `gid`, swap the numeric ID | Another tenant's object returned |
| Mutation authz | replay as lower role or unauthenticated | State changes for the wrong principal |
| Batching | JSON array or aliased operations | Rate limit or OTP attempt count bypassed |
| Subscriptions | another user's channel ID | Events for a channel you do not own |

## Canary
Alias every probe with a unique name such as `hxc7391: __typename` so the canary appears in the response key, not in a generic error. For cross-tenant tests, place a unique marker (for example `hxc7391`) in the test account's profile and search for that marker in the other account's query results. Keep canaries specific enough that a baseline response cannot contain them.

## Minimal payloads
```
{"query":"{ __typename }"}
{"query":"{ __schema { queryType { name } types { name } } }"}
{"query":"{ __type(name: \"User\") { name fields { name type { name kind } } } }"}
{"query":"{ hxc7391 }"}
{"query":"{ s: __schema { t: types { n: name } } }"}
[{"query":"{ user(id: 1) { email } }"},{"query":"{ user(id: 2) { email } }"}]
mutation { a: login(pass: \"0001\", username: \"victim\") { token } b: login(pass: \"0002\", username: \"victim\") { token } }
```

## Encoding and bypasses
- Send the query as `application/json`, `application/graphql`, GET `?query=`, and form-encoded `query=`; servers differ in which they accept.
- Alias sensitive fields (`s: __schema`) to dodge WAF rules written against the literal `__schema`.
- Minify with `{__schema{types{name}}}` and vary whitespace, `#` comments, and trailing commas.
- When introspection is off, harvest names from field suggestions, JS bundles, and persisted-query manifests.
- Try persisted-query fallback: a bad `extensions.persistedQuery` hash sometimes falls back to ad-hoc execution.
- Use array batching when alias batching is blocked, and vice versa.

## Confirmation
Introspection alone is informational. Prove a concrete read or write: fetch an object owned by a second test account using a decoded node ID, or perform a mutation as a lower-privileged session and show the changed state from the owner's session. Control: the same query with your own object ID must return only your own data, and an unauthenticated request must fail. For batching, show the single-request alias call produces more attempts than the per-request limit allows; note that single-threaded resolvers may serialize aliases, so pair with parallel HTTP for races.

## False positives and traps
- An enabled introspection endpoint is not a vulnerability by itself; report it only as context for a concrete impact.
- A GraphQL error object (`"errors":[...]`) with HTTP 200 is not data exposure.
- Type or field names that look sensitive (`Admin`, `Payment`) do not prove access; query one and compare identities.
- Field suggestions are enumeration, not injection.
- Alias batching does not defeat rate limits on single-threaded resolvers; verify with parallel requests.
- Do not submit a mutation IDOR without showing the victim-side state change.

## Write-back
```
hx coverage set --class graphql --shape 'introspection' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method POST --url '<url>' --auth <identity>`. Confirmed Medium or above: `hx finding add --title '<title>' --severity <sev> --class graphql --asset <asset>` then `hx report new --finding <F-ID>`.
