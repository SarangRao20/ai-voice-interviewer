# Interview intelligence

```mermaid
flowchart TD
  R[Role questions and rubric] --> P[Offline ADK resume planner]
  CV[Optional resume] --> P
  P --> V[Validate and cap supplemental questions]
  R --> S[Common questions first]
  V --> S
  S --> A[Live ADK observation agent]
  T[Current question transcript and checkpoint] --> A
  A --> E[Deterministic interview engine]
  E --> T
  E --> Voice[Streaming voice response]
  T --> F[Post-interview evidence evaluator]
  F --> Report[Common criteria and supplemental evidence]
```

The planner uses the existing writer model via ADK, with a bounded direct writer fallback. Resume questions are optional, capped and appended after the common questions. The live agent receives the current question, transcript, evidence state and time budget. It proposes a move; Python owns progression, limits and time. No additional live tool round trips are introduced. The evaluator uses evidence submission and recruiter flag tools. Quote verification checks provenance, not technical truth. Checkpoints remain in the existing persistence layer; ADK sessions are disposable. No new infrastructure is required.

## Validation limits

Unit scenarios cover deterministic behavior, not provider accuracy or speech latency. Live microphone tests, provider integration tests, and load tests are required before claiming production readiness or 10k concurrent capacity. Resume evidence is supplemental; absence of a resume is not a negative signal.

### V4 evidence coverage and optional stretch

The live agent may propose one optional harder probe after demonstrating the common rubric; the engine still enforces time and probe caps. A failed stretch does not erase live baseline evidence. The final evaluator is instructed to distinguish optional depth from baseline requirements and accept valid alternatives. This is not a calibrated difficulty scale: advanced performance is not independently scored yet. The review exposes deterministic counts of supported, partial, incorrect and unresolved common rubric points; coverage is not a hiring score. Supplemental resume evidence is excluded.
