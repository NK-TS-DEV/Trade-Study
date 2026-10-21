import logging
import os

from dotenv import load_dotenv
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import EmailStr

load_dotenv()

conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", 587)),
    MAIL_SERVER=os.getenv("MAIL_SERVER", "smtp.gmail.com"),
    MAIL_FROM_NAME=os.getenv("MAIL_FROM_NAME", "Trade&Study"),
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
)


async def send_verification_email(email: EmailStr, token: str):
    try:
        frontend_url = "http://localhost:5173/verify"
        link = f"{frontend_url}?token={token}"

        html = f"""
               <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eaeaea; border-radius: 8px;">
                   <h2 style="color: #333;">Вітаємо у Trade&Study! 🎉</h2>
                   <p>Дякуємо за реєстрацію. Будь ласка, натисніть на кнопку нижче, щоб підтвердити свою електронну пошту:</p>
                   <div style="text-align: center; margin: 30px 0;">
                       <a href="{link}" style="background-color: #007BFF; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">Підтвердити пошту</a>
                   </div>
                   <p style="color: #778; font-size: 14px;">Якщо ви не реєструвалися на нашому сайті, просто проігноруйте цей лист.</p>
               </div>
               """

        message = MessageSchema(
            subject="approve in Trade&Study",
            recipients=[email],
            body=html,
            subtype=MessageType.html,
        )

        fm = FastMail(conf)
        await fm.send_message(message)
    except Exception as e:
        logging.exception(f"Failed to send email to {email}: {e}")
