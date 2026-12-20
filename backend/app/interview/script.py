from collections.abc import Mapping

from app.interview.domain import Question, Script


def build_script(role: Mapping) -> Script:
    """The fixed script for a stored role: same questions, same order, for every candidate."""
    return Script(
        role=role["title"],
        duration_seconds=role["duration_minutes"] * 60,
        candidate=role.get("candidate_name") or "",
        profile=role.get("profile") or "",
        resume_topic=next((q["topic"] for q in role["questions"] if q.get("section") and q.get("topic")), ""),
        questions=tuple(
            Question(
                q["id"],
                q["text"],
                "\n".join(line.strip() for line in q["expectation"].splitlines() if line.strip()),
                q.get("section", ""),
                q.get("claim", ""),
                q.get("focus", ""),
            )
            for q in role["questions"]
        ),
    )
