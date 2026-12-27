import logging
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from html import escape
from functools import lru_cache
from pathlib import Path
from string import Template

from app.core.config import settings

logger = logging.getLogger(__name__)

TEMPLATE_PATH = (
    Path(__file__).resolve().parents[1]
    / "templates"
    / "contact_notification.html"
)


class EmailDeliveryError(Exception):
    """Raised when a contact email cannot be delivered."""


@lru_cache(maxsize=1)
def _load_contact_template() -> Template:
    return Template(TEMPLATE_PATH.read_text(encoding="utf-8"))


def _render_contact_html(
    *,
    name: str,
    email: str,
    subject: str,
    message: str,
    submitted_at: datetime,
) -> str:
    timestamp = submitted_at.astimezone(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )
    escaped_message = escape(message).replace("\r\n", "\n").replace("\r", "\n")
    escaped_message = escaped_message.replace("\n", "<br>")

    return _load_contact_template().safe_substitute(
        sender_name=escape(name),
        sender_email=escape(email, quote=True),
        subject=escape(subject),
        message=escaped_message,
        submitted_at=escape(timestamp),
    )


def _build_contact_email(
    *,
    name: str,
    email: str,
    subject: str,
    message: str,
    submitted_at: datetime,
) -> EmailMessage:
    recipient = settings.CONTACT_RECIPIENT_EMAIL.strip()
    sender = (settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME).strip()
    if not recipient or not sender:
        raise EmailDeliveryError("Email sender or recipient is not configured.")

    timestamp = submitted_at.astimezone(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )
    email_message = EmailMessage()
    email_message["From"] = sender
    email_message["To"] = recipient
    email_message["Reply-To"] = email
    email_message["Subject"] = f"New Portfolio Inquiry - {name}"
    email_message["Date"] = submitted_at.strftime("%a, %d %b %Y %H:%M:%S %z")

    plain_text = (
        "Portfolio Contact Notification\n\n"
        f"Sender's Full Name: {name}\n"
        f"Sender's Email Address: {email}\n"
        f"Subject: {subject}\n"
        f"Submission Date and Time: {timestamp}\n\n"
        f"Message:\n{message}\n"
        "\nThis message was sent through your portfolio contact form.\n"
    )
    email_message.set_content(plain_text)
    email_message.add_alternative(
        _render_contact_html(
            name=name,
            email=email,
            subject=subject,
            message=message,
            submitted_at=submitted_at,
        ),
        subtype="html",
    )
    return email_message


def send_contact_email(
    *,
    name: str,
    email: str,
    subject: str,
    message: str,
    submitted_at: datetime,
) -> None:
    if not settings.SMTP_USERNAME or not settings.SMTP_PASSWORD:
        raise EmailDeliveryError("SMTP credentials are not configured.")

    email_message = _build_contact_email(
        name=name,
        email=email,
        subject=subject,
        message=message,
        submitted_at=submitted_at,
    )

    try:
        if settings.SMTP_USE_SSL:
            smtp_client = smtplib.SMTP_SSL(
                settings.SMTP_HOST,
                settings.SMTP_PORT,
                timeout=20,
            )
        else:
            smtp_client = smtplib.SMTP(
                settings.SMTP_HOST,
                settings.SMTP_PORT,
                timeout=20,
            )

        with smtp_client:
            if settings.SMTP_USE_TLS and not settings.SMTP_USE_SSL:
                smtp_client.starttls()
            smtp_client.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            smtp_client.send_message(email_message)
    except (smtplib.SMTPException, OSError, ValueError) as exc:
        logger.exception("SMTP delivery failed for portfolio contact message.")
        raise EmailDeliveryError("The email service rejected the message.") from exc
