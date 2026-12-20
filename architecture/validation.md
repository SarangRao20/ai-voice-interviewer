# Validation and limitations

Common role rubric remains fixed. Optional probe depth is a descriptive label, not a calibrated ability score. Advanced questions are shown separately, not added to the baseline denominator. Resume evidence is supplemental.

The live path performs no extra model calls. Probe metadata is persisted with the interviewer turn. Older checkpoints remain readable.

## Release gates

- Run backend tests with project dependencies and frontend lint/build.
- Run provider-backed interviews with correct alternatives, contradictory answers, unclear audio and prompt injection. Compare common rubric coverage across resumes.
- Verify refresh/redeploy, interruption and report retries on staging.
- Measure p50/p95 end-to-end reply latency and concurrency; do not claim 10k capacity without load tests.
- Inspect report evidence links and mobile layout.

The evaluator still interprets technical meaning probabilistically. No psychometric difficulty calibration or independent automated correctness oracle is claimed. Human review is required for hiring decisions.
