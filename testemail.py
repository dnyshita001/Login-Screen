from dotenv import load_dotenv
import os
import smtplib

load_dotenv()

email = os.getenv("EMAIL_USER")
password = os.getenv("EMAIL_PASSWORD")

print("Trying login with:", email)

try:
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()

    server.login(email, password)

    print("✅ LOGIN SUCCESSFUL")

    server.quit()

except Exception as e:
    print("❌ LOGIN FAILED")
    print(e)