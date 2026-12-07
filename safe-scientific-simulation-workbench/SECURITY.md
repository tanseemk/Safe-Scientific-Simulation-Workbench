# Security policy

Report suspected vulnerabilities privately to the repository maintainer.
Do not publish credentials or private transcripts in issues.

S3W is **not a sandbox**. It is a safety-harness portfolio project that keeps
model output on a validation/solving path, but a malicious host process or
dependency can still escape or access local resources. Do not expose the local
server to a network, run untrusted code in it, or treat the worker isolation as
a security boundary.
