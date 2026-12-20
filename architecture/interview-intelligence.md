# Interview intelligence

```mermaid
flowchart TD
  R[Role questions and rubric] --> P[Offline ADK resume planner]
  CV[Optional resume] --> P
  P --> V[Validate and cap supplemental questions]
  R --> S[Common questions first]
  V --> S
  S --> PR[Deterministic pre-router\nHindi/English + conflict resolution]
  T[Current question transcript and checkpoint] --> PR
  PR -->|restart / late hearing / explicit repeat| E[Deterministic interview engine]
  PR -->|1 node per turn| N["Focused ADK phase node\n(warmup | explain_reframe | core | explore | wrap_up)"]
  N --> E
  E --> SAN[Spoken reply sanitizer\nno bare fragments, no repeats]
  SAN --> T
  SAN --> Voice[Streaming voice response]
  T --> F[Post-interview evidence evaluator]
  F --> Report[Evaluator summary, common criteria, hint attribution & unscored strengths]
```

The planner uses the existing writer model via ADK, with a bounded direct writer fallback. Resume questions are optional, capped and appended after the common questions.

On the live call, a deterministic pre-router resolves unambiguous Hindi/English requests (with conflict priority so requests to repeat or explain always beat a stray skip/next marker), then picks **exactly one** focused Google ADK phase node (`warmup`, `explain_reframe`, `core`, `explore`, or `wrap_up`). Every turn executes **at most 1 LLM call**—there is no hidden second retry call on the live path. Python owns progression, clock safety, restart limits (without resetting the interview clock), hint/reframe caps, and spoken reply sanitization. Checkpoints remain in PostgreSQL with backwards-compatible defaults; ADK sessions are disposable.

## Fairness & Validation Limits

- Common rubric criteria are scored strictly from common role turns and relevant final clarifications. Resume discussions, optional stretches, and unscored strengths exploration (`x*` turns) are excluded from the common rubric and surfaced separately.
- Core question text stays verbatim unless explicitly flagged as `reframed` for an unfamiliar background, and answers given after a hint are deterministically attributed in the report.
- Unit and transcript-replay tests cover deterministic routing, single-call execution, fairness guards, and checkpoint compatibility, not provider accuracy or speech latency. Live microphone tests and load tests are still required before claiming production readiness or 10k concurrent capacity.
