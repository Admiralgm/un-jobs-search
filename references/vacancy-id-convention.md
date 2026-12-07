# Vacancy ID Extraction Convention

To ensure deduplication and tracking accuracy, use these source-specific patterns to find the actual identifier for a job.

| Organization | ID Pattern | Location on Page / URL |
| :--- | :--- | :--- |
| **World Bank Group** | `req[0-9]{5}` (e.g., req36524) | Found under "Job #:" in the detail table or "reqXXXXX" in the URL. |
| **UNICEF** | Dual format: `JobSystemID/#RefNumber` (e.g., `593133/#00136822`) | **VACANCY ID** = PageUp Job System ID ("Job no:" field). **REF NUMBER** = `#XXXXXX` from job title. Log in tracker as `JobSystemID/#RefNumber`. |
| **ITU** | 10-digit numeric or VN | URL path (e.g., 1153253155) or "Requisition ID" in text. |
| **IOM** | 8-digit numeric or CFA/VN | Labeled as "Vacancy Notice Number" or in Detail URL. |
| **Impactpool** | 7-digit numeric | The unique ID in the URL structure (e.g., `/jobs/1212561`). |
| **ECB** | 121xxxx pattern | Numeric ID in the URL or "Reference number". |
| **UNOPS** | REQ-[0-9]* | Labeled "Vacancy code" or "Job ID". |
| **IAEA** | inner 6-digit of the Taleo requisition, e.g. `013530` from `2026/0457 (013530)` | `Job Description - <title> (2026/0457 (013530))` header line of the saved JD. |
| **PCA (pca.int)** | NONE — the employment page carries no numeric id at all | Use the Rule for Generation below; resolve the page by exact-title search. |

## Filename prefixes are NOT vacancy IDs
A scraper can file many postings under one shared filename prefix (`IAEA_2026_Section_Head_*.md`),
so the prefix is useless as a tracker VID and a VID glob over `JD_FILES` returns several unrelated
files (or the wrong one). Derive the tracker VID from the posting's own unique requisition token
read from the JD header, keep the agency prefix for cross-portal uniqueness (`IAEA_013530`), and
print the resolved FULL path when citing the JD in a scoring record.

## Rule for Generation
If NO numeric or alphanumeric ID is found:
1. Concatenate `Title` + `Organization` + `Location`.
2. Generate a 6-digit hash using Python `hashlib.shake_256`.
3. Format as `[GEN-XXXXXX]`.
4. This ensures that the same job found in two different batches gets the same stable ID for deduplication.
5. **The brackets belong in the tracker row and the JD header ONLY — strip them from
   the filename** (`PCA_GEN-C4C823_<Title>.md`). `[` … `]` is a shell glob character
   class, so a bracketed filename breaks every `find JD_FILES -name '*<vid>*'`
   lookup and the row then reads as "JD never scraped". The bare `GEN-C4C823`
   substring in the filename still matches a bracket-free grep of the VID.