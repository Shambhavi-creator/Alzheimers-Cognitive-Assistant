# ============================================================
# emergency_help.py
# Alzheimer’s Family Recognition & Emergency Help System
# ============================================================

import pyttsx3
import smtplib
import threading
import time

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# ============================================================
# EMAIL CONFIGURATION
# ============================================================

SENDER_EMAIL = "shambhavijm024@gmail.com"
SENDER_PASSWORD = "nwtkpnnocdnkaydo"
RECEIVER_EMAIL = "nidhishreehm@gmail.com"

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587


# ============================================================
# EMERGENCY SETTINGS
# ============================================================

SPEAK_REPEAT_COUNT = 5
SPEAK_INTERVAL = 1
EMAIL_TIMEOUT = 15


# ============================================================
# GLOBAL VARIABLES
# ============================================================

engine = None

engine_lock = threading.Lock()
emergency_lock = threading.Lock()

emergency_running = False


# ============================================================
# INITIALIZE TEXT-TO-SPEECH
# ============================================================

def initialize_engine():
    """
    Initializes pyttsx3 safely.
    """

    global engine

    if engine is not None:
        return True

    try:
        engine = pyttsx3.init()

        # Speech speed
        engine.setProperty("rate", 150)

        # Volume
        engine.setProperty("volume", 1.0)

        return True

    except Exception as e:
        print("❌ Text-to-speech initialization error:", e)
        engine = None
        return False


# ============================================================
# SPEAK EMERGENCY MESSAGE
# ============================================================

def speak_help():
    """
    Repeatedly announces the emergency message.
    """

    global emergency_running

    if not initialize_engine():
        print("❌ Voice alert unavailable.")
        return

    try:

        for i in range(SPEAK_REPEAT_COUNT):

            if not emergency_running:
                break

            try:

                with engine_lock:

                    engine.say(
                        "Help! Help! I need help! "
                        "Please assist me immediately."
                    )

                    engine.runAndWait()

            except Exception as e:
                print("❌ Voice alert error:", e)

            # Wait between announcements
            for _ in range(SPEAK_INTERVAL * 10):

                if not emergency_running:
                    break

                time.sleep(0.1)

    finally:

        print("🔊 Emergency voice alert finished.")


# ============================================================
# SEND EMAIL ALERT
# ============================================================

def send_email_alert():
    """
    Sends emergency email to the caregiver.
    """

    # Check configuration
    if (
        not SENDER_EMAIL
        or not SENDER_PASSWORD
        or not RECEIVER_EMAIL
        or SENDER_EMAIL == "yourmail@gmail.com"
        or SENDER_PASSWORD == "your_app_password"
        or RECEIVER_EMAIL == "caregiver@gmail.com"
    ):

        print("⚠ Emergency email configuration is incomplete.")

        print()
        print("Please update:")
        print("SENDER_EMAIL")
        print("SENDER_PASSWORD")
        print("RECEIVER_EMAIL")
        print()

        return False

    server = None

    try:

        # ----------------------------------------------------
        # Create email
        # ----------------------------------------------------

        msg = MIMEMultipart()

        msg["From"] = SENDER_EMAIL
        msg["To"] = RECEIVER_EMAIL
        msg["Subject"] = "EMERGENCY ALERT - Alzheimer Patient"

        body = """
EMERGENCY ALERT

The patient has pressed the HELP button in the
Alzheimer's Family Recognition & Memory Support System.

Immediate assistance may be required.

Please check on the patient as soon as possible.

This is an automated emergency notification.
"""

        msg.attach(
            MIMEText(body.strip(), "plain", "utf-8")
        )

        # ----------------------------------------------------
        # Connect to Gmail SMTP
        # ----------------------------------------------------

        print("📧 Connecting to email server...")

        server = smtplib.SMTP(
            SMTP_SERVER,
            SMTP_PORT,
            timeout=EMAIL_TIMEOUT
        )

        server.ehlo()

        server.starttls()

        server.ehlo()

        server.login(
            SENDER_EMAIL,
            SENDER_PASSWORD
        )

        # ----------------------------------------------------
        # Send email
        # ----------------------------------------------------

        server.send_message(msg)

        print("✅ Emergency email sent successfully.")

        return True

    except smtplib.SMTPAuthenticationError:

        print("❌ Email authentication failed.")

        print(
            "Check your Gmail address and Gmail App Password."
        )

        return False

    except smtplib.SMTPConnectError:

        print("❌ Could not connect to Gmail SMTP server.")

        return False

    except TimeoutError:

        print("❌ Email server connection timed out.")

        return False

    except Exception as e:

        print("❌ Emergency email error:", e)

        return False

    finally:

        if server is not None:

            try:
                server.quit()

            except Exception:
                pass


# ============================================================
# START EMERGENCY HELP
# ============================================================

def trigger_emergency_help():
    """
    Starts voice alert and email alert simultaneously.

    This function is non-blocking and safe to call from
    the Tkinter HELP button.
    """

    global emergency_running

    with emergency_lock:

        if emergency_running:

            print("⚠ Emergency alert is already active.")

            return False

        emergency_running = True

    print()
    print("=" * 55)
    print("🚨 EMERGENCY HELP ACTIVATED")
    print("=" * 55)

    # --------------------------------------------------------
    # Voice alert thread
    # --------------------------------------------------------

    voice_thread = threading.Thread(
        target=speak_help,
        daemon=True,
        name="EmergencyVoiceThread"
    )

    # --------------------------------------------------------
    # Email alert thread
    # --------------------------------------------------------

    email_thread = threading.Thread(
        target=send_email_alert,
        daemon=True,
        name="EmergencyEmailThread"
    )

    voice_thread.start()
    email_thread.start()

    return True


# ============================================================
# STOP EMERGENCY HELP
# ============================================================

def stop_emergency_help():
    """
    Stops the emergency voice announcement.

    The email cannot be recalled once it has already been sent.
    """

    global emergency_running

    with emergency_lock:
        emergency_running = False

    print("🛑 Emergency voice alert stopped.")


# ============================================================
# CHECK STATUS
# ============================================================

def is_emergency_running():
    """
    Returns True if emergency alert is currently active.
    """

    return emergency_running