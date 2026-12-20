# Reviewing technical evidence

Use the same role, question order, time limit and rubric for every candidate in a comparison. Write one observable requirement per line before interviewing. A line should describe a capability and the depth expected. A product name is rarely the capability. Changing the rubric warrants a new comparison group.

For “What happens when the cache loses a key?” a suitable point is “Describes how to read from a durable source on a miss.” A separate point could ask how to repopulate the cache if the interviewer actually requests it.

| Answer | Interpretation for this point |
| --- | --- |
| “Read it from the database again.” | Supported. That answers the recovery question. |
| “Read the original object from durable storage.” | Supported through a different implementation. |
| “We have backups.” | Partial if it identifies a relevant source but leaves the read path unclear. |
| “Eviction always deletes the original database row.” | Incorrect claim. Verify the quoted statement in context. |
| “Could you repeat that?” or ambiguous audio | Unresolved. Ask again or seek human review. |

## What the code enforces

The common questions come first. Timing for a second core probe depends only on common questions. Mood can affect reassurance, never the probe cap. Follow-ups can simplify the wording or seek a missing detail. A stretch starts after all baseline points are supported. Once marked, the rest of that question stays outside final scoring. This includes corrections during a stretch, so inspect the transcript when those matter.

The final evaluator receives only common questions and eligible turns. It may credit evidence across common questions. The same quote checks run for ADK and the fallback. Quotes must appear in a candidate turn. Boundaries and nearby negation checks are conservative heuristics. They may miss subtle qualifiers or reject useful fragments. Check the full turn. When accepted findings disagree on a point, it is withheld and flagged. The model is instructed to submit only a clearly corrected position. Detecting corrections and technically equivalent solutions still requires judgment.

Coverage counts points with evidence, including incorrect claims. It measures completeness. Never use it as an automatic shortlist threshold. A recruiter should inspect citations, check conflicts and offer the same follow-up opportunity for consequential gaps. The original transcript includes optional material. Existing stored reports are not automatically rescored.

## Verification

Run the backend suite with Python 3.13, PostgreSQL and Redis 7. Scripted tests exercise the actual tool path and compare assessment inputs with and without optional material. These tests do not measure provider accuracy.

From backend, with the configured provider credentials, run

```sh
PYTHONPATH=. uv run python tests/benchmarks/run_benchmark.py
```

This sends 54 synthetic cases through the final evaluator and can consume provider credits. The expected labels are illustrative engineering fixtures. Keep them outside production prompts. Check both the confusion counts and disagreement within the 12 matched groups. Identical wrong labels can appear consistent. Review the recorded model per case when fallback providers are enabled.

Before a hiring rollout, have two technical reviewers independently label held-out role-specific recordings with candidate consent, adjudicate disagreements, and check repeated model runs against those labels. Compare audio with transcripts to separate speech errors from grading errors. Track false negatives on correct alternatives, false positives, missing evidence, and differences across language variants. Include interruptions, accents, silence, and counterexamples. Investigate individual errors and rerun after any rubric, model or transcription change.
