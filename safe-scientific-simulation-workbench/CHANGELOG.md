# Changelog

## 1.4.0 — in progress

### T02: fuzz and property tests

- Added seeded standard-library fuzz/property coverage for validation, units,
  parser input, bridge operations, and proof-token construction.
- Made validation robust to mixed candidate key types and huge integers.
- Caped offline parser input at 100,000 characters and kept the parser on a
  fixed set of candidate keys.
