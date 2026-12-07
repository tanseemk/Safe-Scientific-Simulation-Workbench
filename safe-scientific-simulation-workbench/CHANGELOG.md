# Changelog

## 1.4.0 — in progress

### T02: fuzz and property tests

- Added seeded standard-library fuzz/property coverage for validation, units,
  parser input, bridge operations, and proof-token construction.
- Made validation robust to mixed candidate key types and huge integers.
- Caped offline parser input at 100,000 characters and kept the parser on a
  fixed set of candidate keys.

### T03: token usage and cost accounting

- Added provider usage parsing and per-attempt/case usage totals.
- Added token totals, per-case median/p95, retry tokens, and wasted retry
  accounting to benchmark rows and reports.
- Added a deterministic synthetic mock provider; missing live usage renders as
  `n/a` rather than zero.

### T04: grounding check

- Added prompt-number extraction and `UNGROUNDED_VALUE` validation for
  parser-produced candidates before settings can be minted.
- Added UI confirmation provenance and documentation of grounding limitations.

### T05: smarter retry policy

- Added `smart`/`always` retry policies to the pipeline, CLI, benchmark, and API.
- Added skipped-retry and stop-reason accounting.
- Measured 10/10 task success for both policies on the pilot fixture; smart used
  2 retries versus 7 for always.

### T06: evidence bundle command

- Added secret-scanned evidence zip collection and a generated evidence report.
- Live evidence remains unavailable until a real provider run is committed.
