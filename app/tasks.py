import smtplib
from email.message import EmailMessage

from loguru import logger

from celery_app import celery_app
from config import settings


@celery_app.task(bind=True, autoretry_for=(Exception,),
                 retry_backoff=5, retry_kwargs={"max_retries": 3})
def send_mail(self, to_email: str, subj: str, content: str) -> dict:
    msg = EmailMessage()
    msg.set_content(content)
    msg['Subject'] = subj
    msg['From'] = settings.FROM_EMAIL
    msg['To'] = to_email

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(settings.FROM_EMAIL, settings.EMAIL_PASSWORD)
            server.send_message(msg)
            logger.info(f"Mail sent to {to_email}")
    except Exception:
        logger.exception("Error sending email")
        raise
