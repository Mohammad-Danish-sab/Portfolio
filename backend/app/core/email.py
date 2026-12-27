import logging
import smtplib
from datetime import datetime
from email.message import EmailMessage
from html import escape

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    """Raised when a contact email cannot be delivered."""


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

    recipient = settings.CONTACT_RECIPIENT_EMAIL.strip()
    sender = (settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME).strip()
    if not recipient or not sender:
        raise EmailDeliveryError("Email sender or recipient is not configured.")

    email_message = EmailMessage()
    email_message["From"] = sender
    email_message["To"] = recipient
    email_message["Reply-To"] = email
    email_message["Subject"] = f"[Portfolio Contact] {subject}"
    email_message["Date"] = submitted_at.strftime("%a, %d %b %Y %H:%M:%S %z")

    timestamp = submitted_at.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    plain_text = (
        "New portfolio contact message\n\n"
        f"Name: {name}\n"
        f"Email: {email}\n"
        f"Subject: {subject}\n"
        f"Submitted: {timestamp}\n\n"
        f"Message:\n{message}\n"
    )
    email_message.set_content(plain_text)

    html_text = (
        "<h2>New portfolio contact message</h2>"
        f"<p><strong>Name:</strong> {escape(name)}</p>"
        f"<p><strong>Email:</strong> {escape(email)}</p>"
        f"<p><strong>Subject:</strong> {escape(subject)}</p>"
        f"<p><strong>Submitted:</strong> {escape(timestamp)}</p>"
        f"<p><strong>Message:</strong></p><p>{escape(message).replace(chr(10), '<br>')}</p>"
    )
    email_message.add_alternative(html_text, subtype="html")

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
