import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from app.core.config import settings
from app.core.email import _build_contact_email


class ContactEmailTemplateTests(unittest.TestCase):
    def setUp(self):
        self.smtp_username = patch.object(
            settings,
            "SMTP_USERNAME",
            "sender@example.com",
        )
        self.smtp_from_email = patch.object(
            settings,
            "SMTP_FROM_EMAIL",
            "sender@example.com",
        )
        self.recipient = patch.object(
            settings,
            "CONTACT_RECIPIENT_EMAIL",
            "owner@example.com",
        )
        self.smtp_username.start()
        self.smtp_from_email.start()
        self.recipient.start()
        self.addCleanup(self.smtp_username.stop)
        self.addCleanup(self.smtp_from_email.stop)
        self.addCleanup(self.recipient.stop)

    def test_builds_professional_email_with_reply_to(self):
        message = _build_contact_email(
            name="Ada Lovelace",
            email="ada@example.com",
            subject="Project inquiry",
            message="I would like to discuss a project.",
            submitted_at=datetime(2026, 12, 27, 12, 30, tzinfo=timezone.utc),
        )

        self.assertEqual(message["Subject"], "New Portfolio Inquiry - Ada Lovelace")
        self.assertEqual(message["Reply-To"], "ada@example.com")

        html = message.get_body(preferencelist=("html",)).get_content()
        self.assertIn("Portfolio Contact Notification", html)
        self.assertIn("Ada Lovelace", html)
        self.assertIn("I would like to discuss a project.", html)
        self.assertIn("2026-12-27 12:30:00 UTC", html)
        self.assertIn(
            "This message was sent through your portfolio contact form.",
            html,
        )

    def test_escapes_sender_values_in_html(self):
        message = _build_contact_email(
            name="<script>alert('name')</script>",
            email="ada@example.com",
            subject="<b>subject</b>",
            message="<img src=x onerror=alert('message')>",
            submitted_at=datetime(2026, 12, 27, 12, 30, tzinfo=timezone.utc),
        )

        html = message.get_body(preferencelist=("html",)).get_content()
        self.assertNotIn("<script>", html)
        self.assertNotIn("<b>subject</b>", html)
        self.assertNotIn("<img src=x", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("&lt;b&gt;subject&lt;/b&gt;", html)


if __name__ == "__main__":
    unittest.main()
