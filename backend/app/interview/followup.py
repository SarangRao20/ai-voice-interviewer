"""The mail a candidate gets once their interview is over."""

import asyncio
from uuid import UUID

import asyncpg

from app.roles import mail

# Keeps a reference to each send, so it is not garbage collected before it finishes.
_sending: set[asyncio.Task] = set()


async def thank_candidate(pool: asyncpg.Pool, interview_id: UUID) -> None:
    """Sends at most once, and only for a candidate who answered something. Like invites, it goes out
    only for roles owned by a recruiter allowed to send mail: the address is typed by whoever holds
    the link."""
    row = await pool.fetchrow(
        "UPDATE interviews i SET thanked_at = now() FROM roles r, users u "
        "WHERE i.id = $1 AND r.id = i.role_id AND u.id = r.owner_id AND i.status = 'ended' "
        "AND i.thanked_at IS NULL AND i.candidate_email IS NOT NULL AND lower(u.email) = ANY($2::text[]) "
        "AND i.checkpoint -> 'turns' @> '[{\"speaker\": \"candidate\"}]' "
        "RETURNING i.candidate_email, i.candidate_name, r.title",
        interview_id,
        mail.senders(),
    )
    if row is None:
        return
    message = mail.thank_you_message(row["candidate_email"], row["candidate_name"], row["title"])
    # In the background: a slow mail server must not hold up the end of the call.
    task = asyncio.create_task(mail.send(message))
    _sending.add(task)
    task.add_done_callback(_sending.discard)
