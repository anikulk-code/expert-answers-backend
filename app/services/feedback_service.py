"""Emails visitor feedback to the site owner through Gmail.

Settings (App Service environment variables, never in the repo):
    FEEDBACK_GMAIL_ADDRESS       account that sends the mail
    FEEDBACK_GMAIL_APP_PASSWORD  a Google app password for that account
    FEEDBACK_TO                  where to send it (optional, default: the same account)
"""
import os
import re
import smtplib
from email.message import EmailMessage
from typing import Optional

_EMAIL = re.compile(r"[^@\s<>,;]+@[^@\s<>,;]+")


def send_feedback(message: str, contact: Optional[str] = None, path: Optional[str] = None) -> None:
    """Send one feedback email. Raises if it could not be handed to Gmail."""
    sender = os.environ["FEEDBACK_GMAIL_ADDRESS"]
    # Google shows app passwords in groups of four; accept them pasted as shown.
    password = "".join(os.environ["FEEDBACK_GMAIL_APP_PASSWORD"].split())

    email = EmailMessage()
    email["Subject"] = "Vedanta Answers feedback"
    email["From"] = sender
    email["To"] = os.getenv("FEEDBACK_TO") or sender
    if contact and _EMAIL.fullmatch(contact):
        email["Reply-To"] = contact
    email.set_content(
        f"{message}\n\n--\nPage: {path or 'unknown'}\nReply to: {contact or 'not given'}\n"
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
        smtp.login(sender, password)
        smtp.send_message(email)
