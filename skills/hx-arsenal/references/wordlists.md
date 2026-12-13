# Wordlists

Use the smallest list that answers the question. A large list against production
is noise, rate-limit risk, and a weak signal.

## Sources

| Source | Use | Notes |
|---|---|---|
| The target's own observed paths | Best first list | From `raw/`, JS, browser traffic |
| SecLists `Discovery/Web-Content/common.txt` | General paths | ~4.7k; start smaller |
| SecLists `Discovery/Web-Content/raft-small-words.txt` | Small path list | ~4k |
| SecLists `Discovery/Web-Content/api/` | API endpoints | Version-specific |
| SecLists `Discovery/Web-Content/burp-parameter-names.txt` | Parameter names | For hidden params |
| jhaddix `all.txt` | Subdomains | Passive/active DNS; large |
| Assetnote wordlists | Modern paths/params | Check license and scope |
| `rockyou.txt` | Password testing | Only with explicit authorization; never spray real users |

If a local clone exists (for example under `~/wordlists` or a SecLists clone),
record the exact path and date in the phase log. If not, use a small built-in
list or the target's own paths.

## Selection rules

1. **Observed before guessed.** Start with the paths, parameters, and hosts the
   application actually uses.
2. **Small before large.** 50-100 paths, then expand only where the response
   differs from a soft-404 baseline.
3. **Context before volume.** An API wordlist on an HTML app is noise.
4. **One dimension at a time.** Do not combine a new wordlist with a new payload
   family; you will not know what produced a hit.
5. **Stop on a signal.** If a path returns a real handler, investigate it before
   continuing the list.

## Soft-404 baseline

Record a control for a bogus path on each host:

```bash
for p in /zzz-nope-12345 /qqq-other-98765; do
  curl -sk -m 12 -o /tmp/b -w "%{http_code} %{size_download} " "https://$HOST$p"
  sha256sum /tmp/b | cut -c1-12
done
```

A path is not "found" until its response differs from the control in status,
length, or body hash. An SPA returns 200 for everything; the baseline is the only
way to tell.

## Parameter names

- Start with the names in the target's JS and forms.
- Add a small hidden-parameter list (debug, admin, test, role, redirect, url,
  next, return, callback, file, path, template).
- Do not fuzz every parameter on every endpoint; pick the endpoint where the
  parameter would change behavior.

## Wordlist hygiene

- Record the exact file, line count, and date.
- Do not commit wordlists to the workspace.
- Do not use a wordlist that contains credentials or real user data.
- Respect the program's rate limits and the target's capacity.
- If a list produces 429/503, stop and reduce.
