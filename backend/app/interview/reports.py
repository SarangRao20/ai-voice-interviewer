"""Postgres tracks unfinished reports; Redis carries only their interview IDs to Celery."""

import asyncio
import logging
from uuid import UUID, uuid4

import asyncpg
from celery import Celery

from app.config import settings
from app.db.pool import register_codecs
from app.interview import analysis, llm

log = logging.getLogger(__name__)
celery = Celery("interview_reports", broker=settings.redis_url)
celery.conf.update(
    task_default_queue="interview_reports",
    task_ignore_result=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)


async def dispatch(pool):
    """Lease before publishing. A crashed publisher or worker leaves a job eligible for redelivery."""
    while True:
        try:
            rows = await pool.fetch("""
                UPDATE interviews SET report_due=now()+interval '5 minutes'
                WHERE id IN (SELECT id FROM interviews WHERE report_status IN ('pending','running')
                             AND report_due<=now() ORDER BY report_due LIMIT 20 FOR UPDATE SKIP LOCKED)
                RETURNING id
            """)
            for row in rows:
                try:
                    await asyncio.to_thread(generate.apply_async, args=[str(row["id"])], retry=False)
                except Exception:
                    log.exception("Could not publish report %s", row["id"])
                    await pool.execute(
                        "UPDATE interviews SET report_due=now()+interval '10 seconds' "
                        "WHERE id=$1 AND report_status='pending'",
                        row["id"],
                    )
        except Exception:
            log.exception("Report dispatch failed")
        await asyncio.sleep(2)


@celery.task
def generate(interview_id: str):
    asyncio.run(run_report(UUID(interview_id)))


async def run_report(interview_id: UUID):
    conn = await asyncpg.connect(settings.database_url)
    owner = uuid4()
    try:
        await register_codecs(conn)
        # A session lock disappears on disconnect, including worker death.
        if not await conn.fetchval("SELECT pg_try_advisory_lock(hashtextextended($1, 0))", str(interview_id)):
            return
        row = await conn.fetchrow(
            """
            UPDATE interviews i SET report_status='running', report_owner=$2,
                report_due=now()+interval '5 minutes', report_attempts=report_attempts+1
            FROM roles r WHERE i.id=$1 AND i.role_id=r.id AND i.status='ended'
                AND i.report_status IN ('pending','running') AND NOT i.checkpoint ? 'analysis'
            RETURNING i.checkpoint, coalesce(i.questions,r.questions) AS questions, i.report_attempts
        """,
            interview_id,
            owner,
        )
        if not row:
            return
        turns = row["checkpoint"].get("turns", [])
        try:
            async with asyncio.timeout(240):
                result = (
                    await analysis.evaluate(row["questions"], turns)
                    if any(t["speaker"] == "candidate" for t in turns)
                    else {"findings": {}, "intents": {}, "model": None}
                )
                analysis.flag_disagreements(result, row["questions"], row["checkpoint"])
        except Exception:
            log.exception("Report attempt %s failed for %s", row["report_attempts"], interview_id)
            await conn.execute(
                """
                UPDATE interviews SET report_status=CASE WHEN report_attempts>=3 THEN 'failed' ELSE 'pending' END,
                    report_due=now()+interval '30 seconds' * report_attempts WHERE id=$1 AND report_owner=$2
            """,
                interview_id,
                owner,
            )
            raise
        await conn.execute(
            """
            UPDATE interviews SET report_status='completed',
                checkpoint=jsonb_set(checkpoint,'{analysis}',$3::jsonb) WHERE id=$1 AND report_owner=$2
        """,
            interview_id,
            owner,
            result,
        )
    finally:
        await conn.close()
        await llm.close_client()
