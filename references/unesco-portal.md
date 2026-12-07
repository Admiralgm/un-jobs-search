# UNESCO/SuccessFactors Portal Guide

## Access Pattern
- **URL**: `https://careers.unesco.org/go/All-jobs-openings/784002/`
- **Keyword Search**:
  - Input field: `input[title="Search by Keyword"]`
  - Button: `button:contains("Search Jobs")` or typically the button right after the input.
- **Result Table**:
  - Located within a `table` with summary "Search results for...".
  - Rows are `<tr>`.
  - Links are inside `class="jobTitle-link"` or similar.

## Data Points Extraction
- **Job ID (Actual ID)**: Extract using regex from the `href` attribute (e.g., `1359193257`).
- **Grade**: Extracted from `tr.cells[3]`.
- **Deadline**: Extracted from `tr.cells[4]`. Format: `DD/MM/YYYY`. Convert to `YYYY-MM-DD`.

## Detail Page — full JD + deadline from PLAIN CURL (no browser)
The listing page is JS-rendered, but the **job detail page is not**. Plain curl with a
browser UA returns HTTP 200 and the complete JD (~100KB):
```bash
curl -s -L -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36" \
  "https://careers.unesco.org/job/<slug>/<numericJobId>/" -o /tmp/unesco.html -w "HTTP=%{http_code} SIZE=%{size_download}\n"
```
- Only the numeric job ID routes; the slug is decorative.
- Check `HTTP=200` and a size in the tens of KB — a small body means a shell/error page, not a JD.
- Extract text by stripping `<script>/<style>`, turning `</p>|</div>|</li>|</h1-6>|<br>` into newlines, then removing tags and unescaping entities.
- Header block carries: Type of contract, Level, Hiring Unit, Duty Station, Work location, Duration, Hiring open to, `Application deadline (Midnight UTC−4 Time) : DD/MM/YYYY`.
- Body carries ASSIGNMENTS, DELIVERABLES, CONTRACT DURATION, payment instalments and the full REQUIRED QUALIFICATIONS.
This makes the per-vacancy **live deadline verification** step a one-liner for UNESCO — no Camoufox tab required, so a Camoufox outage does not block a UNESCO deadline check.

## browser_console Extraction Snippet
```javascript
Array.from(document.querySelectorAll('tr')).slice(2).map(tr => {
    const link = tr.querySelector('a')?.href;
    const actualId = link ? link.split('/').filter(p => p.match(/^\d+$/))[0] : null;
    return {
        title: tr.querySelector('a')?.innerText,
        vacancyId: actualId,
        link: link,
        location: tr.cells[1]?.innerText,
        grade: tr.cells[3]?.innerText,
        deadline: tr.cells[4]?.innerText
    };
}).filter(j => j.title)
```
