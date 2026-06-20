from email.message import EmailMessage
import os
import random
import re
import smtplib

from dotenv import load_dotenv
from flask import Flask, render_template, request, session


load_dotenv(".env")

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

EMAIL_USER = os.getenv("EMAIL_USER", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")

VALID_USER = "admin"
VALID_PASSWORD = "Admin@123"
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_or_create_captcha():
    captcha = session.get("captcha")
    if not captcha:
        captcha = str(random.randint(1000, 9999))
        session["captcha"] = captcha
    return captcha


def rotate_captcha():
    captcha = str(random.randint(1000, 9999))
    session["captcha"] = captcha
    return captcha


def is_valid_email(email):
    return bool(EMAIL_PATTERN.match((email or "").strip()))


def send_email(recipient_email, subject, body):
    if not EMAIL_USER or not EMAIL_PASSWORD:
        return False, "Email settings are not configured."

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = EMAIL_USER
    message["To"] = recipient_email
    message.set_content(body)

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
            server.starttls()
            server.login(EMAIL_USER, EMAIL_PASSWORD)
            server.send_message(message)
        return True, "Email sent successfully."
    except Exception as exc:
        return False, f"Failed to send email: {exc}"


def render_login(message="", userid="", email=""):
    return render_template(
        "login.html",
        captcha=get_or_create_captcha(),
        message=message,
        userid=userid,
        email=email,
    )


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        session.pop("otp", None)
        session.pop("email", None)
        return render_login()

    userid = (request.form.get("userid") or "").strip()
    password = request.form.get("password") or ""
    email = (request.form.get("email") or "").strip()
    captcha_input = (request.form.get("captcha") or "").strip()
    captcha = get_or_create_captcha()

    if not userid:
        return render_login("User ID is required", userid=userid, email=email)

    if not password:
        return render_login("Password is required", userid=userid, email=email)

    if not email:
        return render_login("Email is required", userid=userid, email=email)

    if not is_valid_email(email):
        return render_login("Enter a valid email address", userid=userid, email=email)

    if captcha_input != captcha:
        rotate_captcha()
        return render_login("Invalid CAPTCHA", userid=userid, email=email)

    if userid != VALID_USER or password != VALID_PASSWORD:
        return render_login("Invalid User ID or Password", userid=userid, email=email)

    otp = str(random.randint(100000, 999999))
    session["otp"] = otp
    session["email"] = email

    sent, send_message = send_email(
        email,
        "OTP Verification",
        f"Your OTP is: {otp}"
    )

    if not sent:
        session.pop("otp", None)
        session.pop("email", None)
        return render_login(send_message, userid=userid, email=email)

    return render_template(
        "otp.html",
        message="OTP sent to your email."
    )


@app.route("/verifyotp", methods=["POST"])
def verifyotp():
    entered_otp = (request.form.get("otp") or "").strip()

    if entered_otp != session.get("otp"):
        return render_template(
            "otp.html",
            message="Invalid OTP"
        )

    sent, success_message = send_email(
        session.get("email", ""),
        "Login Successful",
        "Your account has been logged in successfully."
    )

    session.pop("otp", None)
    session.pop("email", None)

    return render_template(
        "success.html",
        message=success_message if sent else success_message,
    )


if __name__ == "__main__":
    app.run(debug=True)