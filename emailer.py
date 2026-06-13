"""Outbound email via Resend (https://resend.com).

Reads RESEND_API_KEY and RESEND_FROM_EMAIL from .env. Until you verify your
own domain in the Resend dashboard, you can send test emails from
onboarding@resend.dev (only to the email address on your Resend account).
"""

import requests

import config

RESEND_API_URL = "https://api.resend.com/emails"


def resend_configured() -> bool:
    return bool(config.RESEND_API_KEY)


def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send a plain-text email through Resend.

    Returns {"id": ...} on success.
    Raises RuntimeError with a readable message on any failure.
    """
    if not resend_configured():
        raise RuntimeError(
            "Resend is not configured. Add RESEND_API_KEY to your .env file."
        )

    sender = f"{config.SENDER_NAME} <{config.RESEND_FROM_EMAIL}>"
    response = requests.post(
        RESEND_API_URL,
        headers={
            "Authorization": f"Bearer {config.RESEND_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "from": sender,
            "to": [to_email],
            "subject": subject,
            "text": body,
        },
        timeout=20,
    )

    if response.status_code in (200, 201):
        return response.json()

    try:
        detail = response.json().get("message", response.text)
    except ValueError:
        detail = response.text
    raise RuntimeError(f"Resend error ({response.status_code}): {detail}")
