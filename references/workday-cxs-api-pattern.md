# Workday cxs JSON API Pattern

Verified on WVI (`worldvision.wd1.myworkdayjobs.com`, 304 jobs), WFP (`wd3.myworkdaysite.com`, tenant `wfp`) and IMF (`imf.wd5.myworkdayjobs.com`, tenant `imf`). Applies to any Workday tenant — but read the tenant base/site from the table at the top of `run_workday.py` instead of guessing a host: the host varies per tenant and a wrong spelling fails at the DNS/connect layer, not with a useful HTTP error.

## Endpoints (no browser needed — plain curl)
- Listings: `POST https://{host}/wday/cxs/{tenant}/{site}/jobs` body `{"appliedFacets":{},"limit":20,"offset":0}`; add `"searchText":"…"` to search.
- JD: `GET https://{host}/wday/cxs/{tenant}/{site}{externalPath}` (externalPath from the listing, e.g. `/job/Rome-Italy/Assistant-Executive-Director--Workplace-and-Management_JR126593`).
- Headers: `Content-Type: application/json`, `Accept: application/json`, browser User-Agent.

## Closing date — `endDate` IS authoritative
`jobPostingInfo.endDate` carries the real closing date as a plain `YYYY-MM-DD` (WFP `JR126593` → `2026-11-12`; `JR109701-1` → `2027-01-15`; IMF `26-R9936-1` → `2026-11-12`). Use it directly.
- **Never subtract a day.** The −1 rule belongs to INSPIRA only, where `endDate` is a `...T03:59:59Z` timestamp with midnight-rollover grace. Over-applying it to Workday dates every row a day early — a tracker can show IMF/WFP rows one day ahead of the live portal for exactly this reason.
- Fall back to inline JD text (`deadline` / `closing date` / `apply before`) only when `endDate` is absent or null.
- Exception to "use it directly": when the JD body prints an explicit deadline datetime exactly one day BEFORE `endDate` (a `23:59 local`-time UTC-rollover artifact), the body date is what applicants see — record the EARLIER body-stated date and note both values in the verification pass. This is choosing between two stated dates, never arithmetic on `endDate`; blanket subtraction stays forbidden.

## Saved-JD URL → cxs transform (verification passes)
A saved JD's `**URL:**` line carries the BROWSER url, not `externalPath` — regexing it for `/wday/cxs/` fails with "URL not cxs-shaped" and reads as an unverifiable row. Transform instead: `https://{host}/en-US/{A}/job/{rest}` (or `.../en-US/recruiting/{tenant}/{site}/job/{rest}`) → `https://{host}/wday/cxs/{tenant}/{site}/job/{rest}`. The first segment after the locale reveals the pair: IMF `/en-US/IMF/job/…` → tenant `imf`, site `IMF`; WFP `/en-US/recruiting/wfp/job_openings/job/…` → tenant `wfp`, site `job_openings`. Confirm spellings against the tenant table at the top of `run_workday.py` rather than guessing.
- **The tenant token is LOWERCASE in the cxs path; the site segment keeps its case.** `/wday/cxs/IMF/IMF/…` answers **HTTP 502 Bad Gateway** — indistinguishable from a transient upstream fault, so a hand-built URL with the uppercase tenant reads as "API down" while the row is perfectly live. `/wday/cxs/imf/IMF/…` returns the card. Treat a 502 on a cxs URL you constructed yourself as a construction fault first, a transient fault second.
- **Never parse the tenant/site pair with one generic regex.** The `recruiting/` variant shifts the segments, so `en-US/(?:recruiting/)?([^/]+)/job/` captures `recruiting` as the tenant for WFP and yields no URL at all (`unknown url type: 'None'`). Branch on whether the path contains `/recruiting/`, or hard-code the pair from the tenant table.

## searchText matches TITLES, not requisition ids
`searchText: "R9936"` returns `total: 0`; `searchText: "STADS"` returns the row. A req-id search only works when the id also appears in `bulletFields` (WFP exposes it there). To resolve a specific id, search its TITLE words, or page the listing and match on `externalPath`.

## Pagination trap
Offset 0 returns `total: N`; every subsequent page returns `total: 0` but still returns 20 jobPostings. NEVER break pagination on `total` — paginate until two consecutive empty batches (hard cap ~600). Facet queries (appliedFacets with facet value IDs) DO return real totals.

## JD JSON shape
- Body HTML: `jobPostingInfo.jobDescription` → convert with li/br/p strip + html.unescape.
- Metadata: `jobPostingInfo.{title,jobReqId,location,additionalLocations,timeType,postedOn,startDate,endDate,externalUrl}`; org: `hiringOrganization.name`.

## Eligibility extraction (WVI-specific, generalize with care)
- `Applicant Types Accepted:` tail = `Local Applicants Only` vs `Local and International Applicants (IA's) Accepted`.
- `IMPORTANT INFORMATION` block in global roles: "open to candidates based in countries where WVI is legally registered" — cross-check against the listing's hiring countries; Serbia is not a WVI registration country.
- `workerSubType` facet IDs unreliable (office jobs tagged International) — never gate on facet alone.
- Christian-identity clause (devotions/chapel) is standard on WV JDs — flag as personal-preference signal.

## HTTP client transport — `urllib` gets 429, `requests` gets 200
Some tenants sit behind a Cloudflare bot layer that fingerprints the HTTP CLIENT, not just its headers. A `POST` to `/wday/cxs/{tenant}/{site}/jobs` answers **HTTP 429 Too Many Requests** to every `urllib.request` call — even with a full Chrome `User-Agent`, `Content-Type: application/json` and `Accept: application/json` — while `curl` and the `requests` library get **HTTP 200** with the complete listing on the identical URL, headers and JSON body.

- **Signature:** the scraper dies in well under a second on its FIRST listing POST with 429, while a manual `curl -X POST` to the same endpoint immediately returns `{"total": N, "jobPostings": [...]}`. That combination means client fingerprint — not rate limiting, not a dead portal, not a wrong payload shape.
- **Do not** burn retries on `User-Agent`, `Referer`, `Origin`, `Accept-Language` or `Accept-Encoding`: none of them change the answer, because the discriminator is the client stack (HTTP version / TLS / header order), not a header value. A truncated UA is still worth correcting, but it is not the fix.
- **Fix:** route every cxs call through `requests` — `requests.post(url, json=payload)` for listings, `requests.get(url)` for JD details — and keep the existing retry/backoff loop. Do not hand-add `Accept-Encoding: gzip` to a `urllib` request: `requests` decodes compression itself, whereas the manual header raises `UnicodeDecodeError: 0x8b` on the response body.
- **Prove it in ONE probe** before editing the scraper: same URL, body and headers through `urllib` and through `requests`; a 429/200 split settles both the diagnosis and the fix.

## Fetch hygiene
- ThreadPoolExecutor ×5, retry ×5 with 1.5s×(n+1) backoff; transient 502s occur.
- ~304 JDs in <60s at 5 workers.
