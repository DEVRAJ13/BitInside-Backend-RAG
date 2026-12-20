import os
import smtplib
import logging
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()   # make SMTP_* available even if this module is imported first

logger = logging.getLogger(__name__)

def send_email(to: str, subject: str, html: str, text: str):
    msg = EmailMessage()
    msg["From"] = os.getenv("MAIL_FROM")
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)                      # plain-text fallback
    msg.add_alternative(html, subtype="html")

    try:
        with smtplib.SMTP(os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT", 587)), timeout=10) as s:
            s.starttls()
            s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
            s.send_message(msg)
        logger.info("Email sent to %s", to)
    except Exception:
        logger.exception("Failed to send email to %s", to)   # user can hit "resend"


def send_verification_email(to: str, first_name: str, token: str):
    link = f"{os.getenv('APP_URL')}/api/v1/auth/verify-email?token={token}"
    hours = os.getenv("VERIFY_TOKEN_TTL_HOURS", "24")
    html = f"""
      <p>Hi {first_name},</p>
      <p>Thanks for registering. Please verify your email:</p>
      <p><a href="{link}" style="background:#2563eb;color:#fff;padding:10px 18px;
         border-radius:6px;text-decoration:none">Verify email</a></p>
      <p>This link expires in {hours} hours. If you didn't sign up, ignore this email.</p>
    """
    text = f"Hi {first_name},\n\nVerify your email: {link}\n\nExpires in {hours} hours."
    send_email(to, "Verify your email", html, text)