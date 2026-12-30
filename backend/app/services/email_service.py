import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("email_service")


def is_smtp_configured() -> bool:
    return bool(settings.SMTP_HOST and settings.SMTP_HOST.strip())


def send_password_reset_email(to_email: str, raw_reset_token: str) -> bool:
    """Sends a password reset email via SMTP STARTTLS when SMTP_HOST is configured."""
    if not is_smtp_configured():
        return False

    msg = EmailMessage()
    msg["Subject"] = f"{settings.PROJECT_NAME} — Password Reset Request"
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email
    reset_url = f"{settings.FRONTEND_URL.rstrip('/')}/?reset_token={raw_reset_token}"
    msg.set_content(
        f"You requested a password reset for your {settings.PROJECT_NAME} account.\n\n"
        f"Reset token (valid for {settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes):\n"
        f"{raw_reset_token}\n\n"
        f"Or open this link:\n{reset_url}\n\n"
        "If you did not request this, you can safely ignore this email."
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
            smtp.ehlo()
            smtp.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(msg)
        logger.info("Sent password reset email to %s", to_email)
        return True
    except Exception as exc:
        logger.error("Failed to send password reset email: %s", exc)
        return False
