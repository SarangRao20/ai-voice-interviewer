from statistics import median
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.auth.dependencies import CurrentUser
from app.interview.followup import thank_candidate
from app.interview.scoring import summarize
from app.roles.schemas import text

router = APIRouter(prefix="/api/reviews")

# The parts of a reply's latency recorded by app/voice/session.py, in the order they happen.
LATENCY_STAGES = ("silenceMs", "sttMs", "waitMs", "thinkMs", "speakMs")


class DecisionIn(BaseModel):
    outcome: Literal["Advance", "Reject"]
    note: text(1000)


def criterion(question, findings, turns, final=True, failed=False, gaps=None):
    supported = {f["point"] for f in findings if f["result"] == "supported"}
    results = {f["result"] for f in findings}
    if "incorrect" in results and len(results) > 1:
        rating = "mixed"
    elif "incorrect" in results:
        rating = "incorrect"
    elif len(supported) == len([p for p in question["expectation"].splitlines() if p.strip()]):
        rating = "met"
    elif findings:
        rating = "partial"
    else:
        rating = "not_assessed"
    evidence = []
    for finding in findings:
        citation = {"turnId": finding["turnId"], "quote": finding["quote"]}
        if citation not in evidence:
            evidence.append(citation)
    reason = " ".join(f["reason"] for f in findings)
    if not reason:
        reason = "No verified evidence for this criterion." if turns else "This question was not reached."
    answered = any(turn["speaker"] == "candidate" for turn in turns)
    pending = not final and any(turn.get("evaluationPending") for turn in turns)
    if not turns:
        missing = "Question not reached"
    elif not answered:
        missing = "No answer recorded"
    elif failed:
        missing = "Final evaluation unavailable"
    elif pending:
        missing = "Live evaluator unavailable · final evaluation pending"
    elif not final:
        missing = "Awaiting final evaluation"
    else:
        missing = "No verified evidence"
    by_point = {f["point"]: f for f in findings}
    points = []
    for index, label in enumerate(filter(None, map(str.strip, question["expectation"].splitlines())), 1):
        finding = by_point.get(index)
        gap = (gaps or {}).get(str(index), "") if answered and final else ""
        points.append({
            "label": label,
            "result": finding["result"] if finding else ("Unresolved" if gap else missing),
            "reason": finding["reason"] if finding else gap,
            "evidence": {"turnId": finding["turnId"], "quote": finding["quote"]} if finding else None,
        })
    return {
        "points": points,
        "id": question["id"],
        "name": question["criterion"],
        "supplemental": bool(question.get("section")),
        "expectation": question["expectation"],
        "rating": rating,
        "reasoning": reason,
        "evidence": evidence,
    }


def responsiveness(turns: list[dict]) -> dict | None:
    """How quickly the interviewer answered: median and slowest reply, stages, and per-turn trace."""
    measured = [turn["latency"] for turn in turns if turn.get("latency")]
    traced = [
        {
            "at": turn.get("at", 0),
            "node": (turn.get("trace") or {}).get("node", ""),
            "model": (turn.get("trace") or {}).get("model"),
            "modelMs": (turn.get("trace") or {}).get("modelMs", 0),
            "tokens": (turn.get("trace") or {}).get("tokens"),
            "routerHit": bool((turn.get("trace") or {}).get("routerHit")),
            "fallback": bool((turn.get("trace") or {}).get("fallback")),
            "totalMs": (turn.get("latency") or {}).get("totalMs"),
        }
        for turn in turns
        if turn.get("speaker") == "interviewer" and turn.get("trace")
    ]
    if not measured:
        return None
    totals = [latency["totalMs"] for latency in measured]
    return {
        "replies": len(measured),
        "medianMs": round(median(totals)),
        "slowestMs": max(totals),
        "stagesMs": {
            stage: round(median(latency[stage] for latency in measured)) for stage in LATENCY_STAGES
        },
        **({"traces": traced} if traced else {}),
    }


@router.get("")
async def completed(request: Request, user: CurrentUser):
    pool = request.app.state.pool
    # A disconnected call can reach its deadline while no voice worker is running.
    expired = await pool.fetch(
        "UPDATE interviews i SET status='ended', report_status='pending', report_due=now(), ended_at=i.started_at+r.duration_minutes*interval '1 minute' "
        "FROM roles r WHERE i.role_id=r.id AND r.owner_id=$1 AND i.status='live' "
        "AND i.started_at+r.duration_minutes*interval '1 minute' <= now() RETURNING i.id",
        user["id"],
    )
    for interview in expired:
        await thank_candidate(pool, interview["id"])
    rows = await pool.fetch(
        "SELECT i.id, i.candidate_name, r.title FROM interviews i JOIN roles r ON i.role_id=r.id "
        "WHERE r.owner_id=$1 AND i.status='ended' ORDER BY i.ended_at DESC",
        user["id"],
    )
    return [dict(row) for row in rows]


@router.get("/{interview_id}")
async def read_review(interview_id: UUID, request: Request, user: CurrentUser):
    row = await request.app.state.pool.fetchrow(
        "SELECT r.title, COALESCE(i.questions, r.questions) AS questions, i.candidate_name, i.candidate_email, i.checkpoint, i.report_status, i.decision, "
        "extract(epoch FROM i.ended_at-i.started_at)::int AS duration FROM interviews i "
        "JOIN roles r ON r.id=i.role_id WHERE i.id=$1 AND r.owner_id=$2 AND i.status='ended'",
        interview_id,
        user["id"],
    )
    if not row:
        raise HTTPException(404, "Interview not found")
    state = row["checkpoint"]
    turns = state.get("turns", [])
    read = state.get("analysis")
    status = "completed" if read else row["report_status"]
    if status is None:
        # Older interviews predate the report queue. Schedule them on first review.
        await request.app.state.pool.execute(
            "UPDATE interviews SET report_status='pending', report_due=now() WHERE id=$1 AND report_status IS NULL",
            interview_id,
        )
        status = "pending"
    criteria = []
    for question in row["questions"]:
        group = [t for t in turns if t["question"] == question["id"]]
        if read:
            findings = read["findings"].get(question["id"], [])
        else:
            findings = state.get("assessments", {}).get(question["id"], [])
            if group and group[-1] is turns[-1] and turns[-1]["speaker"] == "candidate":
                findings = []  # The last answer was saved but its interpretation did not finish.
        if question.get("section"):
            findings = []
        rated = criterion(
            question, findings, group, final=bool(read), failed=status == "failed",
            gaps=(read or {}).get("gaps", {}).get(question["id"]),
        )
        if question.get("section"):
            rated.update(
                points=[], reasoning="Supplemental context only",
                evidence=[{"turnId": t["id"], "quote": t["text"]} for t in group if t["speaker"] == "candidate"],
            )
        asked_as = next((t["askedAs"] for t in group if t.get("askedAs")), None)
        criteria.append(rated | {
            "note": (read or {}).get("notes", {}).get(question["id"]),
            "hintUsed": any(t.get("hint") for t in group),
            "reframed": any(t.get("reframed") for t in group),
            "skipped": any(t.get("skipped") for t in group),
            "askedAs": asked_as if asked_as and asked_as != question["text"] else None,
            "advancedQuestions": [
                {"turnId": t["id"], "quote": t["text"], "depth": t.get("depth", "application")}
                for t in group if t.get("stretch")
            ],
        })
    covered = sum(bool(c["evidence"]) for c in criteria if not c["supplemental"])
    fallback_summary = (
        f"Verified transcript evidence is available for {covered} common role {'criterion' if covered == 1 else 'criteria'}."
    )
    evaluator_summary = " ".join(str((read or {}).get("summary") or "").split())
    # Unscored candidate strengths/background quotes kept strictly separate from common rubric scoring.
    strengths_highlights = [
        {
            "source": "explore" if t["question"].startswith("x") else "intro",
            "turnId": t["id"],
            "quote": t["text"],
        }
        for t in turns
        if t["speaker"] == "candidate"
        and (t["question"] == "intro" or t["question"].startswith("x"))
        and len(t["text"].split()) >= 6
    ][:6]
    return {
        "id": interview_id,
        "role": row["title"],
        "candidate": row["candidate_name"],
        "email": row["candidate_email"],
        "durationSeconds": row["duration"] or 0,
        "decision": row["decision"],
        "criteria": criteria,
        "rubricCoverage": summarize(criteria) if read else None,
        "reportStatus": status,
        "analysisModel": read.get("model") if read else None,
        "summary": (evaluator_summary or fallback_summary) if read else None,
        "strengthsHighlights": strengths_highlights,
        "transcript": [
            turn | {"intent": read["intents"][turn["id"]]} if read and turn["id"] in read["intents"] else turn
            for turn in turns
        ],
        "responsiveness": responsiveness(turns),
    }


@router.post("/{interview_id}/decision")
async def decide(interview_id: UUID, body: DecisionIn, request: Request, user: CurrentUser):
    saved = await request.app.state.pool.fetchval(
        "UPDATE interviews i SET decision=$3 FROM roles r WHERE i.role_id=r.id AND r.owner_id=$2 "
        "AND i.id=$1 AND i.status='ended' RETURNING i.decision",
        interview_id,
        user["id"],
        body.model_dump(),
    )
    if saved is None:
        raise HTTPException(404, "Interview not found")
    return saved
