"""Words the recogniser should listen for: it otherwise hears "cache" as "cash"."""

import re

from app.interview.domain import Script

COMMON = ["API", "cache", "caching", "Redis", "Postgres", "PostgreSQL", "MongoDB", "SQL", "index", "query", "schema", "latency", "throughput", "JWT", "TTL", "OAuth", "O(1)", "hash map", "repository", "Swagger", "Kafka", "queue", "webhook", "WebSocket", "Docker", "Kubernetes", "deployment", "rollback", "microservice", "FastAPI", "Python", "TypeScript", "React", "Next.js", "Node.js", "endpoint", "idempotency", "transaction", "replication", "RBAC", "query plan", "EXPLAIN ANALYZE", "embeddings", "reranking", "RAG"]
# The service takes 200. Fewer leaves less room for a word to be written where it was not said.
LIMIT = 80
# Names and acronyms: a capital after the first letter, or a digit or dot inside the word.
DISTINCTIVE = re.compile(r"\b[A-Za-z]+(?:[A-Z][a-z]*|[0-9]+|\.[a-z]+)[A-Za-z0-9]*\b")


def keyterms(script: Script) -> list[str]:
    """The candidate's name and this interview's own names first, then terms common to technical answers."""
    text = " ".join([script.profile, *(f"{q.text} {q.expectation} {q.claim}" for q in script.questions)])
    return list(dict.fromkeys([*script.candidate.split(), *DISTINCTIVE.findall(text), *COMMON]))[:LIMIT]
