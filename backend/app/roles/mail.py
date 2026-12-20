"""Sends a candidate their invite link over SMTP with STARTTLS."""

import asyncio
import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.config import settings

log = logging.getLogger(__name__)


def senders() -> list[str]:
    """The recruiter accounts that may send mail; none until a mail server is configured."""
    if not settings.smtp_host:
        return []
    return [address.strip().lower() for address in settings.invite_senders.split(",") if address.strip()]


def can_send(recruiter_email: str) -> bool:
    return recruiter_email.lower() in senders()


def _message(to: str, subject: str, body: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = settings.smtp_from or settings.smtp_user
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    return message


def invite_message(to: str, name: str, role: str, minutes: int, link: str) -> EmailMessage:
    # Header values must be one line.
    name, role = " ".join(name.split()), " ".join(role.split())
    return _message(
        to,
        f"Your voice interview for {role}",
        f"Hi {name},\n\n"
        f"You are invited to a first-round voice interview for the {role} role. It takes up to "
        f"{minutes} minutes and is run by Roundzero, an AI interviewer. A person on the hiring team makes the decision.\n\n"
        f"Open this link in a browser with a microphone:\n{link}\n\n"
        f"The link works for one interview and expires in {settings.invite_days} days.\n",
    )


def thank_you_message(to: str, name: str, role: str) -> EmailMessage:
    name, role = " ".join(name.split()), " ".join(role.split())
    return _message(
        to,
        f"We received your interview for {role}",
        f"Hi {name},\n\n"
        f"Thank you for completing the interview for the {role} role. Your responses have been recorded.\n\n"
        "The hiring team will review them and get back to you about the next steps. "
        "There is nothing more you need to do.\n\n"
        "Best regards,\nThe hiring team\n",
    )


def _deliver(message: EmailMessage) -> None:
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)


async def send(message: EmailMessage) -> bool:
    try:
        await asyncio.to_thread(_deliver, message)
        return True
    except (OSError, smtplib.SMTPException):
        log.exception("invite mail failed")
        return False
