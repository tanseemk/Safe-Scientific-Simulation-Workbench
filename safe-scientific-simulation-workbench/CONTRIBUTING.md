# Contributing

Before submitting changes, run the complete verification commands in
`AGENT_TASKS.md` (or `npm run doctor`, `npm test`, docs/notebook checks,
examples, and benchmarks).

- Python 3.12 and Node 22+ only; standard library and Node built-ins.
- Do not add runtime dependencies.
- Do not edit frozen prompt corpora or their SHA256 files.
- New prompt suites need a new filename and SHA256 file, with gold labels
  written before the suite is run.
- New validation issues must use a rule ID in
  `packages/contracts/schema/settings.v1.json` under `x-s3w.rules`.
- Add or regenerate generated docs rather than editing `docs/reference/*.md`
  or `notebooks/s3w_live_eval.ipynb` by hand.
