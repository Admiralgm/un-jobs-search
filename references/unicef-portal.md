# UNICEF — jobs.unicef.org listing and detail routes

## Listing
- Route: `https://jobs.unicef.org/jobs/search?page=N`. The legacy `/en-us/listing/?page=N` answers **307** and redirects here; scraping the legacy path returns a page with no job cards, so the loop extracts 0 and stops.
- 30 cards per page. The page prints its own census: `Displaying <b>1 - 30</b> of <b>206</b> in total`. Grade the enumerated card count against that number before calling the scan clean (206 = 30×6 + 26).
- End the walk on a page that yields **0 cards**. Do NOT stop on a short page — the page size is not a fixed contract, and an early break truncates the population silently.

## Card markup
```html
<h3 class="card-title job-search-results-card-title">
  <a href="https://jobs.unicef.org/jobs/<slug>">Title text</a>
</h3>
```
The href is absolute, so every fetch and header build must accept absolute or `/`-relative indifferently.

## Job number
- Absent from the listing card.
- Recover it from the detail page: a standalone 5–7 digit line inside the first ~25 lines of the extracted body.
- **Never take the trailing number of the slug as the job id.** Slugs carry post/grade numbers — `...-fixed-term-3074-cote-d-ivoire` is post #3074 while the job id is 596934. A slug-derived id writes a wrong VID into the filename, the tracker and the archive.

## Dedup
Dedup on the **card URL**, never on the job id: the id is unknown until the detail fetch. A jid-keyed filter seeded with an empty-jid sentinel marks every page after the first as `0 new`, so only page 1 is processed while the run still prints a complete success summary.

## Gates
- No title-level reject during the listing phase. Send every card to the shared `should_fetch_jd(title, body)` and print `DROPPED <jid>: <title> -- <reason>` for each failure.
- A local reject regex in front of the broad gate silently removes a third of the population before it can be triaged — a NEVER-DROP violation, not an optimisation.

## Detail fetch
- `https://jobs.unicef.org/jobs/<slug>` answers 200 to a plain curl with a browser UA when the WAF is not challenging. The closing date reads `Closing at: DD Mon YYYY - HH:MM TZ`, NOT `Deadline:`.
- A 202 with an empty body is the AWS WAF challenge, not a withdrawn vacancy. Retry through the stealth fetcher; do not queue the row.

## Interpreting a run
`Page 1: 0 jobs found, stopping` followed by `No problems.` is a **portal-change signature**, never a market verdict. Confirm against the census line and against a single card URL before writing `portal OK, 0 saved` in a scan report.
