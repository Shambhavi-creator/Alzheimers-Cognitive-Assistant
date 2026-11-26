import mysql.connector as mq
import pyttsx3
import threading
import time
from datetime import datetime, timedelta, time as dtime


# ============================================================
# CONFIG
# ============================================================

DB_HOST = "localhost"
DB_NAME = "alzimers"
DB_USER = "root"
DB_PASSWORD = "root"


# ============================================================
# GLOBAL STATE
# ============================================================

running = False

announcer_thread = None

stop_event = threading.Event()

state_lock = threading.Lock()


# ============================================================
# DATABASE
# ============================================================

def dbconnection():

    return mq.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )


# ============================================================
# TIME CONVERSION
# ============================================================

def convert_to_time(value):

    try:

        if isinstance(
            value,
            timedelta
        ):

            total_seconds = int(
                value.total_seconds()
            )

            total_seconds %= (
                24 * 60 * 60
            )

            hour = (
                total_seconds // 3600
            )

            minute = (
                total_seconds % 3600
            ) // 60

            second = (
                total_seconds % 60
            )

            return dtime(
                hour,
                minute,
                second
            )

        if isinstance(
            value,
            dtime
        ):

            return value

        return None

    except Exception:

        return None


# ============================================================
# ANNOUNCER
# ============================================================

def announcer():

    global running

    print(
        "✅ Medicine announcer started"
    )

    spoken_today = set()

    while not stop_event.is_set():

        now = datetime.now()

        try:

            con = dbconnection()

            cur = con.cursor()

            cur.execute(
                """
                SELECT
                    id,
                    medicine_name,
                    time
                FROM medicine
                """
            )

            medicines = cur.fetchall()

            cur.close()

            con.close()

            for med_id, name, med_time in medicines:

                if stop_event.is_set():

                    break

                medicine_time = convert_to_time(
                    med_time
                )

                if medicine_time is None:

                    print(
                        f"Invalid medicine time for {name}"
                    )

                    continue

                medicine_datetime = datetime.combine(
                    now.date(),
                    medicine_time
                )

                difference = (
                    now -
                    medicine_datetime
                ).total_seconds()

                key = (
                    f"{med_id}_"
                    f"{now.date()}"
                )

                # 30 second tolerance

                if (
                    key not in spoken_today
                    and
                    abs(difference) <= 30
                ):

                    print(
                        f"🔔 Announcing: {name}"
                    )

                    try:

                        engine = pyttsx3.init()

                        engine.setProperty(
                            "rate",
                            145
                        )

                        for _ in range(3):

                            if stop_event.is_set():

                                break

                            engine.say(
                                f"It's time to take {name}"
                            )

                            engine.runAndWait()

                            if not stop_event.is_set():

                                time.sleep(1)

                        engine.stop()

                    except Exception as e:

                        print(
                            "TTS error:",
                            e
                        )

                    spoken_today.add(
                        key
                    )

            # Remove old dates from memory

            current_prefix = (
                f"_"
                f"{now.date()}"
            )

            spoken_today = {
                x for x in spoken_today
                if x.endswith(
                    current_prefix
                )
            }

        except Exception as e:

            print(
                "❌ Announcer database error:",
                e
            )

        # Check every 5 seconds

        for _ in range(5):

            if stop_event.is_set():

                break

            time.sleep(1)

    running = False

    print(
        "🛑 Medicine announcer stopped"
    )


# ============================================================
# START
# ============================================================

def start_medicine_announcer():

    global running
    global announcer_thread

    with state_lock:

        if running:

            print(
                "⚠ Medicine announcer already running."
            )

            return

        stop_event.clear()

        running = True

        announcer_thread = threading.Thread(
            target=announcer,
            daemon=True
        )

        announcer_thread.start()


# ============================================================
# STOP
# ============================================================

def stop_medicine_announcer():

    global running

    with state_lock:

        if not running:

            return

        stop_event.set()

        running = False

    print(
        "Stopping medicine announcer..."
    )