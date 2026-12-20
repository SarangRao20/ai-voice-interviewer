"""Run with PYTHONPATH=. python tests/benchmarks/run_benchmark.py from backend."""

import asyncio
import json
from collections import Counter, defaultdict
from pathlib import Path

from app.config import settings
from app.interview.analysis import evaluate


def load_cases():
    return json.loads(Path(__file__).with_name("golden_answers.json").read_text())


async def benchmark(cases, judge=evaluate):
    counts = Counter()
    comparable = defaultdict(set)
    for case in cases:
        questions = [{"id": "q", "text": case["question"], "expectation": case["expectation"]}]
        turns = [{"id": "t1", "question": "q", "speaker": "candidate", "text": case["answer"]}]
        report = await judge(questions, turns)
        findings = report["findings"].get("q", [])
        actual = findings[0]["result"] if findings else "unresolved"
        expected = case["expected"]
        counts[expected, actual] += 1
        if expected == "supported" and "group" in case:
            comparable[case["group"]].add(actual)
        print(json.dumps({**case, "actual": actual, "model": report.get("model")}, ensure_ascii=False))
    mismatches = sorted(group for group, labels in comparable.items() if len(labels) > 1)
    correct = sum(n for (expected, actual), n in counts.items() if expected == actual)
    print(
        json.dumps(
            {
                "matched": correct,
                "total": len(cases),
                "inconsistent_groups": mismatches,
                "groups": len(comparable),
                "supported_marked_incorrect": counts["supported", "incorrect"],
                "incorrect_marked_supported": counts["incorrect", "supported"],
                "confusion": [
                    {"expected": a, "actual": b, "count": n} for (a, b), n in sorted(counts.items())
                ],
            }
        )
    )
    return int(correct != len(cases) or bool(mismatches))


if __name__ == "__main__":
    if not (settings.google_api_key or settings.groq_api_key):
        raise SystemExit("Configure GOOGLE_API_KEY or GROQ_API_KEY to run the provider benchmark.")
    raise SystemExit(asyncio.run(benchmark(load_cases())))
