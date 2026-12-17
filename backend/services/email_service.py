import logging
import mimetypes
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)

GMAIL_ATTACHMENT_LIMIT = 24 * 1024 * 1024  # Gmail rejects messages over ~25MB


def email_configured():
    return bool(os.getenv("GMAIL_EMAIL") and os.getenv("GMAIL_PASSWORD"))


def send_photo_email(recipient_email, subject, body_text, photo_paths=None):
    """Send an email with one or more photo attachments via Gmail SMTP (App Password).

    photo_paths may be a single path or a list of (path, display_name) / paths.
    Returns (success, message).
    """
    sender_email = os.getenv("GMAIL_EMAIL")
    sender_password = os.getenv("GMAIL_PASSWORD")
    if not sender_email or not sender_password:
        logger.error("Email credentials missing (GMAIL_EMAIL / GMAIL_PASSWORD)")
        return False, "Email is not configured on the server (set GMAIL_EMAIL and GMAIL_PASSWORD)"

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"Drishyamitra AI <{sender_email}>"
    msg["To"] = recipient_email
    msg.set_content(body_text)

    if photo_paths is None:
        photo_paths = []
    elif isinstance(photo_paths, (str, tuple)):
        photo_paths = [photo_paths]

    total = 0
    for item in photo_paths:
        path, name = item if isinstance(item, tuple) else (item, os.path.basename(item))
        if not os.path.exists(path):
            return False, f"Photo file not found on server: {name}"
        total += os.path.getsize(path)
        if total > GMAIL_ATTACHMENT_LIMIT:
            return False, "Attachments too large for one email (25MB limit); send fewer photos"
        ctype, encoding = mimetypes.guess_type(path)
        if ctype is None or encoding is not None:
            ctype = "application/octet-stream"
        maintype, subtype = ctype.split("/", 1)
        with open(path, "rb") as fh:
            msg.add_attachment(fh.read(), maintype=maintype, subtype=subtype, filename=name)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
            smtp.login(sender_email, sender_password)
            smtp.send_message(msg)
        logger.info("Email sent to %s", recipient_email)
        return True, "Success"
    except smtplib.SMTPRecipientsRefused:
        return False, "Invalid recipient address"
    except smtplib.SMTPAuthenticationError:
        return False, "Authentication failed (check the Gmail App Password)"
    except Exception as exc:
        logger.error("SMTP error: %s", exc)
        return False, str(exc)
