# WVI / Workday cxs — HTTP 429 is a client fingerprint, not an outage (2026-11-29)

## Symptom
`run_wvi.py` (and the wave wrapper) dies twice on:

```
urllib.error.HTTPError: HTTP Error 429: Too Many Requests
  at d = req(f"{CXSB}/jobs", {"appliedFacets": {}, "limit": 20, "offset": off})
```

A retry minutes later fails identically, which reads like a tenant/IP rate limit or a portal change.

## What disproves the "rate limit" reading in ONE call
`curl` on the identical URL and payload returns 200:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST \
  "https://worldvision.wd1.myworkdayjobs.com/wday/cxs/worldvision/WorldVisionInternational/jobs" \
  -H 'Content-Type: application/json' -H 'Accept: application/json' \
  -H 'User-Agent: Mozilla/5.0 ... Chrome/126.0.0.0 Safari/537.36' \
  -d '{"appliedFacets":{},"limit":20,"offset":0}'
# -> 200, {"total":315,...}
```

So the portal is healthy and the block is applied to the *HTTP client*, not the IP.

## Four-way probe that isolates the cause

| Variant | Result |
|---|---|
| urllib + script headers | **429** |
| urllib + full browser headers (Referer/Origin/Accept-Language/Accept-Encoding) | not 429 (gzip decode error, i.e. it got through) |
| `requests` + script headers | **200, total=315** |
| `requests` + full browser headers | **200, total=315** |

The UA string is **not** the discriminator — a completed Chrome UA still 429s via urllib. The transport is.

## Fix (applied to `scripts/run_wvi.py` `req()`)

```python
def req(url, payload=None, attempts=5):
    import requests
    for a in range(attempts):
        try:
            if payload is None:
                r = requests.get(url, headers=HDRS, timeout=30)
            else:
                r = requests.post(url, json=payload, headers=HDRS, timeout=30)
            r.raise_for_status()
            return r.json()
        except Exception:
            if a == attempts - 1:
                raise
            time.sleep(1.5 * (a + 1))
```

Keep the 5-attempt backoff and the same return contract (`dict`). Do **not** set `Accept-Encoding`
by hand when using `requests` — it negotiates gzip itself; a manual `gzip, deflate, br` on urllib
produced `UnicodeDecodeError: 0x8b` because the body stays compressed.

## Verified re-run (2026-11-29)

```
LISTINGS: 315 deduped (portal total field: 315)
WVI: 315 listings | 6 new IA-accepted saved | 158 local-only skipped | 151 already saved | 0 errors
DONE: 6 saved (IA-accepted)
```

## Lane outcome of the 6 saves
None earns a tracker row: five are non-ICT (health-resource roster, project coordinator, finance
officer, chief of party/agriculture, risk & compliance). `JR54138 Technical Service Delivery Manager`
is ICT but requires hands-on AWS engineering (Terraform, Lambda, API Gateway, ECS/Fargate, CI/CD,
code review/pairing) and is restricted to "candidates based in countries where World Vision
International is legally registered to operate" — **Serbia is not one**, so it is a legal FAIL
independent of the engineering gap.

## General rule
When a scraper gets 429/403 but `curl` on the same endpoint succeeds, test `requests` before
changing headers, portals, UAs or retry policy: several Cloudflare-fronted Workday/CSOD tenants
score urllib's client fingerprint as a bot and throttle it regardless of headers.
