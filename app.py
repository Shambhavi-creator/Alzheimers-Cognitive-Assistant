import tkinter as tk
from tkinter import messagebox, Menu, ttk
from PIL import Image, ImageTk
import mysql.connector as mq
import cv2
import os
import numpy as np
import pickle
import face_recognition
from datetime import datetime
import pyttsx3
import threading
import queue
import time

from add_medicine import open_add_medicine
from view_medicine import open_view_medicine
from medicine_announcer import start_medicine_announcer, stop_medicine_announcer
from emergency_help import trigger_emergency_help
from cognitivemodel import open_progressive_memory_test


# ============================================================
# CONFIGURATION
# ============================================================

DB_HOST = "localhost"
DB_NAME = "alzimers"
DB_USER = "root"
DB_PASSWORD = "root"

AGE_MODEL = "age_net.caffemodel"
AGE_PROTO = "age_deploy.prototxt"

GENDER_MODEL = "gender_net.caffemodel"
GENDER_PROTO = "gender_deploy.prototxt"

DATA_DIR = "face_data"
SAMPLES_DIR = os.path.join(DATA_DIR, "samples")
EMBED_FILE = os.path.join(DATA_DIR, "embeddings.pkl")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(SAMPLES_DIR, exist_ok=True)


AGE_BUCKETS = [
    "(0-2)",
    "(4-6)",
    "(8-12)",
    "(15-20)",
    "(25-32)",
    "(38-43)",
    "(48-53)",
    "(60-100)"
]

GENDER_LIST = ["Male", "Female"]


# ============================================================
# MODEL LOADING
# ============================================================

age_net = None
gender_net = None

try:

    if not os.path.exists(AGE_MODEL):
        raise FileNotFoundError(AGE_MODEL)

    if not os.path.exists(AGE_PROTO):
        raise FileNotFoundError(AGE_PROTO)

    if not os.path.exists(GENDER_MODEL):
        raise FileNotFoundError(GENDER_MODEL)

    if not os.path.exists(GENDER_PROTO):
        raise FileNotFoundError(GENDER_PROTO)

    age_net = cv2.dnn.readNet(AGE_MODEL, AGE_PROTO)
    gender_net = cv2.dnn.readNet(GENDER_MODEL, GENDER_PROTO)

    print("Age/Gender models loaded successfully.")

except Exception as e:

    print("Age/Gender model loading error:", e)
    age_net = None
    gender_net = None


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
# TTS
# ============================================================

tts_engine = pyttsx3.init()
tts_engine.setProperty("rate", 150)

tts_lock = threading.Lock()


def speak(text):

    def worker():

        try:

            with tts_lock:

                tts_engine.say(text)
                tts_engine.runAndWait()

        except Exception as e:

            print("TTS Error:", e)

    threading.Thread(
        target=worker,
        daemon=True
    ).start()


# ============================================================
# MODERN BUTTON
# ============================================================

class ModernButton(tk.Button):

    def __init__(self, master=None, **kw):

        super().__init__(master=master, **kw)

        self.defaultBackground = self["background"]

        self.bind(
            "<Enter>",
            self.on_enter
        )

        self.bind(
            "<Leave>",
            self.on_leave
        )

    def on_enter(self, event):

        try:
            self["background"] = "#1b4f72"
        except Exception:
            pass

    def on_leave(self, event):

        try:
            self["background"] = self.defaultBackground
        except Exception:
            pass


# ============================================================
# LOAD EMBEDDINGS
# ============================================================

def load_embeddings():

    if not os.path.exists(EMBED_FILE):

        return {}

    try:

        with open(EMBED_FILE, "rb") as f:

            data = pickle.load(f)

        if not isinstance(data, dict):

            return {}

        return data

    except Exception as e:

        print("Embedding loading error:", e)

        return {}


# ============================================================
# LIVE CAMERA
# ============================================================

def open_live_camera(root):

    embeddings = load_embeddings()

    if not embeddings:

        messagebox.showwarning(
            "No Registered Faces",
            "No face embeddings were found.\n\n"
            "Please register at least one relative and collect face samples first.",
            parent=root
        )

        return

    known_ids = list(embeddings.keys())

    known_encodings = []

    valid_ids = []

    for pid in known_ids:

        try:

            enc = np.asarray(
                embeddings[pid]["embedding"],
                dtype=np.float64
            )

            if enc.shape[0] == 128:

                known_encodings.append(enc)
                valid_ids.append(pid)

        except Exception as e:

            print("Invalid embedding:", pid, e)

    known_ids = valid_ids

    if not known_encodings:

        messagebox.showerror(
            "Embedding Error",
            "No valid face embeddings were found.",
            parent=root
        )

        return

    q = queue.Queue()

    stop_event = threading.Event()

    last_seen = {}

    camera_running = True

    # --------------------------------------------------------
    # Popup windows
    # --------------------------------------------------------

    popup_windows = {}

    # --------------------------------------------------------
    # TTS
    # --------------------------------------------------------

    local_tts = pyttsx3.init()
    local_tts.setProperty("rate", 150)

    local_tts_lock = threading.Lock()

    def speak_async(text):

        def worker():

            try:

                with local_tts_lock:

                    local_tts.say(text)
                    local_tts.runAndWait()

            except Exception as e:

                print("Camera TTS error:", e)

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # --------------------------------------------------------
    # Camera worker
    # --------------------------------------------------------

    def recognition_worker():

        nonlocal camera_running

        cap = None

        try:

            cap = cv2.VideoCapture(0)

            if not cap.isOpened():

                q.put({
                    "type": "error",
                    "msg": "Unable to open camera.\n\n"
                           "Please check camera permissions."
                })

                return

            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            while not stop_event.is_set():

                ret, frame = cap.read()

                if not ret:

                    q.put({
                        "type": "error",
                        "msg": "Unable to read camera frame."
                    })

                    break

                rgb = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                face_locations = face_recognition.face_locations(
                    rgb,
                    model="hog"
                )

                face_encodings = face_recognition.face_encodings(
                    rgb,
                    face_locations
                )

                for face_location, face_encoding in zip(
                    face_locations,
                    face_encodings
                ):

                    top, right, bottom, left = face_location

                    now = time.time()

                    matched_pid = None

                    # ------------------------------------------------
                    # Face matching
                    # ------------------------------------------------

                    if known_encodings:

                        distances = face_recognition.face_distance(
                            known_encodings,
                            face_encoding
                        )

                        best_index = int(
                            np.argmin(distances)
                        )

                        best_distance = distances[best_index]

                        if best_distance < 0.50:

                            matched_pid = known_ids[best_index]

                    # ------------------------------------------------
                    # Known person
                    # ------------------------------------------------

                    if matched_pid is not None:

                        if now - last_seen.get(
                            matched_pid,
                            0
                        ) > 8:

                            try:

                                con = dbconnection()

                                cur = con.cursor(
                                    dictionary=True
                                )

                                cur.execute(
                                    """
                                    SELECT
                                        id,
                                        name,
                                        relation,
                                        gender,
                                        memory_note
                                    FROM relatives
                                    WHERE id=%s
                                    """,
                                    (matched_pid,)
                                )

                                row = cur.fetchone()

                                cur.close()
                                con.close()

                            except Exception as e:

                                print(
                                    "Relative DB error:",
                                    e
                                )

                                row = None

                            if row:

                                last_seen[
                                    matched_pid
                                ] = now

                                q.put({
                                    "type": "known",
                                    "data": row
                                })

                    # ------------------------------------------------
                    # Unknown person
                    # ------------------------------------------------

                    else:

                        gender = "Unknown"
                        age = "Unknown"

                        if (
                            age_net is not None
                            and gender_net is not None
                        ):

                            try:

                                face_img = frame[
                                    max(0, top):
                                    min(frame.shape[0], bottom),
                                    max(0, left):
                                    min(frame.shape[1], right)
                                ]

                                if face_img.size > 0:

                                    blob = cv2.dnn.blobFromImage(
                                        cv2.resize(
                                            face_img,
                                            (227, 227)
                                        ),
                                        1.0,
                                        (227, 227),
                                        (
                                            78.426,
                                            87.769,
                                            114.896
                                        ),
                                        swapRB=False
                                    )

                                    gender_net.setInput(
                                        blob
                                    )

                                    gender_prediction = (
                                        gender_net.forward()[0]
                                    )

                                    gender = GENDER_LIST[
                                        int(
                                            np.argmax(
                                                gender_prediction
                                            )
                                        )
                                    ]

                                    age_net.setInput(
                                        blob
                                    )

                                    age_prediction = (
                                        age_net.forward()[0]
                                    )

                                    age = AGE_BUCKETS[
                                        int(
                                            np.argmax(
                                                age_prediction
                                            )
                                        )
                                    ]

                            except Exception as e:

                                print(
                                    "Age/Gender error:",
                                    e
                                )

                        if now - last_seen.get(
                            "unknown",
                            0
                        ) > 8:

                            last_seen[
                                "unknown"
                            ] = now

                            q.put({
                                "type": "unknown",
                                "gender": gender,
                                "age": age
                            })

                    # ------------------------------------------------
                    # Draw face rectangle
                    # ------------------------------------------------

                    color = (
                        (0, 255, 0)
                        if matched_pid
                        else
                        (0, 0, 255)
                    )

                    cv2.rectangle(
                        frame,
                        (left, top),
                        (right, bottom),
                        color,
                        2
                    )

                cv2.imshow(
                    "Live Recognition - Press Q to Quit",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                if key == ord("q"):

                    stop_event.set()

                    break

        except Exception as e:

            q.put({
                "type": "error",
                "msg": str(e)
            })

        finally:

            camera_running = False

            if cap is not None:

                cap.release()

            try:

                cv2.destroyAllWindows()

            except Exception:
                pass

    # --------------------------------------------------------
    # Known person popup
    # --------------------------------------------------------

    def show_known_person(row):

        pid = str(row["id"])

        if pid in popup_windows:

            obj = popup_windows[pid]

            obj["widgets"]["name"].config(
                text=row["name"]
            )

            obj["widgets"]["relation"].config(
                text=f"Relation: {row['relation']}"
            )

            obj["widgets"]["gender"].config(
                text=f"Gender: {row['gender']}"
            )

            obj["widgets"]["memory"].config(
                text=f"Memory Note: {row['memory_note']}"
            )

            obj["win"].lift()

            return

        win = tk.Toplevel(root)

        win.title("Relative Detected")

        win.geometry("420x290")

        win.resizable(False, False)

        win.configure(
            bg="#f4f6f7"
        )

        header = tk.Label(
            win,
            text="👤 Relative Recognized",
            font=("Arial Rounded MT Bold", 16),
            bg="#27ae60",
            fg="white",
            pady=12
        )

        header.pack(fill="x")

        name_lbl = tk.Label(
            win,
            text=row["name"],
            font=("Arial Rounded MT Bold", 20),
            bg="#f4f6f7",
            fg="#1b2631"
        )

        name_lbl.pack(pady=(15, 5))

        relation_lbl = tk.Label(
            win,
            text=f"Relation: {row['relation']}",
            font=("Arial", 12),
            bg="#f4f6f7"
        )

        relation_lbl.pack(pady=4)

        gender_lbl = tk.Label(
            win,
            text=f"Gender: {row['gender']}",
            font=("Arial", 12),
            bg="#f4f6f7"
        )

        gender_lbl.pack(pady=4)

        memory_lbl = tk.Label(
            win,
            text=f"Memory Note: {row['memory_note']}",
            wraplength=370,
            font=("Arial", 11),
            bg="#f4f6f7",
            justify="left"
        )

        memory_lbl.pack(
            pady=10,
            padx=15
        )

        popup_windows[pid] = {
            "win": win,
            "widgets": {
                "name": name_lbl,
                "relation": relation_lbl,
                "gender": gender_lbl,
                "memory": memory_lbl
            }
        }

        win.attributes(
            "-topmost",
            True
        )

        win.after(
            1000,
            lambda: win.attributes(
                "-topmost",
                False
            )
        )

    # --------------------------------------------------------
    # Stranger popup
    # --------------------------------------------------------

    def show_stranger(gender, age):

        pid = "stranger"

        if pid in popup_windows:

            obj = popup_windows[pid]

            obj["widgets"]["info"].config(
                text=(
                    "Unknown Person Detected\n\n"
                    f"Gender: {gender}\n"
                    f"Age: {age}"
                )
            )

            obj["win"].lift()

            return

        win = tk.Toplevel(root)

        win.title("Unknown Person")

        win.geometry("360x230")

        win.resizable(False, False)

        win.configure(
            bg="#f4f6f7"
        )

        header = tk.Label(
            win,
            text="⚠ Unknown Person",
            font=("Arial Rounded MT Bold", 17),
            bg="#c0392b",
            fg="white",
            pady=12
        )

        header.pack(fill="x")

        info_lbl = tk.Label(
            win,
            text=(
                "Unknown Person Detected\n\n"
                f"Gender: {gender}\n"
                f"Age: {age}"
            ),
            font=("Arial", 12),
            bg="#f4f6f7",
            justify="center"
        )

        info_lbl.pack(pady=25)

        popup_windows[pid] = {
            "win": win,
            "widgets": {
                "info": info_lbl
            }
        }

        win.attributes(
            "-topmost",
            True
        )

        win.after(
            1000,
            lambda: win.attributes(
                "-topmost",
                False
            )
        )

    # --------------------------------------------------------
    # Queue polling
    # --------------------------------------------------------

    def poll_queue():

        try:

            while True:

                item = q.get_nowait()

                if item["type"] == "error":

                    messagebox.showerror(
                        "Camera Error",
                        item["msg"],
                        parent=root
                    )

                elif item["type"] == "known":

                    row = item["data"]

                    show_known_person(row)

                    speech = (
                        f"{row['name']}. "
                        f"{row['relation']}. "
                        f"{row['memory_note']}"
                    )

                    speak_async(speech)

                elif item["type"] == "unknown":

                    show_stranger(
                        item["gender"],
                        item["age"]
                    )

                    speak_async(
                        "Unknown person detected"
                    )

        except queue.Empty:

            pass

        if not stop_event.is_set():

            root.after(
                200,
                poll_queue
            )

        else:

            for _, obj in list(
                popup_windows.items()
            ):

                try:

                    obj["win"].destroy()

                except Exception:
                    pass

            popup_windows.clear()

    # --------------------------------------------------------
    # Local TTS
    # --------------------------------------------------------

    def speak_async(text):

        def worker():

            try:

                with local_tts_lock:

                    local_tts.say(text)
                    local_tts.runAndWait()

            except Exception as e:

                print(
                    "TTS error:",
                    e
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    worker = threading.Thread(
        target=recognition_worker,
        daemon=True
    )

    worker.start()

    root.after(
        200,
        poll_queue
    )


# ============================================================
# FACE SAMPLE COLLECTION
# ============================================================

def collect_face_samples(
    person_id,
    person_name,
    samples_dir,
    required_count=20
):

    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades +
        "haarcascade_frontalface_default.xml"
    )

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():

        messagebox.showerror(
            "Camera Error",
            "Unable to access camera."
        )

        return False

    existing_files = [
        f for f in os.listdir(samples_dir)
        if f.lower().endswith(
            (".jpg", ".jpeg", ".png")
        )
    ]

    count = len(existing_files)

    try:

        while count < required_count:

            ret, frame = cap.read()

            if not ret:

                break

            gray = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2GRAY
            )

            faces = cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(80, 80)
            )

            for x, y, w, h in faces:

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 0),
                    2
                )

            cv2.putText(
                frame,
                f"Samples: {count}/{required_count}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                "Press S to capture | Q to cancel",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            cv2.imshow(
                f"Face Registration - {person_name}",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("s"):

                if len(faces) == 0:

                    print(
                        "No face detected."
                    )

                    continue

                x, y, w, h = max(
                    faces,
                    key=lambda r: r[2] * r[3]
                )

                face_img = frame[
                    y:y+h,
                    x:x+w
                ]

                if face_img.size == 0:

                    continue

                timestamp = datetime.now().strftime(
                    "%Y%m%d%H%M%S%f"
                )

                filename = os.path.join(
                    samples_dir,
                    f"{person_id}_{timestamp}.jpg"
                )

                cv2.imwrite(
                    filename,
                    face_img
                )

                count += 1

                print(
                    f"Saved sample {count}/{required_count}"
                )

            elif key == ord("q"):

                break

    except Exception as e:

        messagebox.showerror(
            "Sample Collection Error",
            str(e)
        )

        return False

    finally:

        cap.release()

        cv2.destroyAllWindows()

    return count >= required_count


# ============================================================
# TRAIN FACE EMBEDDING
# ============================================================

def train_and_save_embedding(
    person_id,
    person_name,
    samples_dir
):

    embeddings = load_embeddings()

    sample_files = [
        os.path.join(samples_dir, f)
        for f in os.listdir(samples_dir)
        if f.lower().endswith(
            (".jpg", ".jpeg", ".png")
        )
    ]

    if not sample_files:

        return False

    encodings = []

    for img_path in sample_files:

        try:

            image = face_recognition.load_image_file(
                img_path
            )

            locations = face_recognition.face_locations(
                image,
                model="hog"
            )

            if not locations:

                continue

            encs = face_recognition.face_encodings(
                image,
                locations
            )

            if encs:

                encodings.append(
                    encs[0]
                )

        except Exception as e:

            print(
                "Encoding error:",
                img_path,
                e
            )

    if not encodings:

        return False

    mean_embedding = np.mean(
        encodings,
        axis=0
    )

    embeddings[str(person_id)] = {
        "name": person_name,
        "embedding": mean_embedding
    }

    try:

        with open(
            EMBED_FILE,
            "wb"
        ) as f:

            pickle.dump(
                embeddings,
                f
            )

        return True

    except Exception as e:

        print(
            "Embedding save error:",
            e
        )

        return False


# ============================================================
# REGISTER RELATIVE
# ============================================================

def open_register_page(parent):

    reg_win = tk.Toplevel(parent)

    reg_win.title(
        "Register Relative"
    )

    reg_win.geometry(
        "560x570"
    )

    reg_win.resizable(
        False,
        False
    )

    reg_win.configure(
        bg="#f4f6f7"
    )

    # Header

    tk.Label(
        reg_win,
        text="👨‍👩‍👧  Register Relative",
        font=("Arial Rounded MT Bold", 18),
        bg="#2e86c1",
        fg="white",
        pady=14
    ).pack(fill="x")

    form_frame = tk.Frame(
        reg_win,
        bg="#f4f6f7"
    )

    form_frame.pack(
        pady=25
    )

    # --------------------------------------------------------
    # Name
    # --------------------------------------------------------

    tk.Label(
        form_frame,
        text="Name *",
        font=("Arial", 12),
        bg="#f4f6f7"
    ).grid(
        row=0,
        column=0,
        sticky="w",
        pady=12
    )

    name_entry = tk.Entry(
        form_frame,
        font=("Arial", 12),
        width=30,
        relief="flat",
        bg="#ecf0f1"
    )

    name_entry.grid(
        row=0,
        column=1,
        pady=12,
        padx=15
    )

    # --------------------------------------------------------
    # Relation
    # --------------------------------------------------------

    tk.Label(
        form_frame,
        text="Relation *",
        font=("Arial", 12),
        bg="#f4f6f7"
    ).grid(
        row=1,
        column=0,
        sticky="w",
        pady=12
    )

    relation_combo = ttk.Combobox(
        form_frame,
        values=[
            "Father",
            "Mother",
            "Brother",
            "Sister",
            "Son",
            "Daughter",
            "Husband",
            "Wife",
            "Grandfather",
            "Grandmother",
            "Uncle",
            "Aunt",
            "Friend",
            "Other"
        ],
        state="readonly",
        width=28,
        font=("Arial", 11)
    )

    relation_combo.grid(
        row=1,
        column=1,
        pady=12,
        padx=15
    )

    # --------------------------------------------------------
    # Gender
    # --------------------------------------------------------

    tk.Label(
        form_frame,
        text="Gender *",
        font=("Arial", 12),
        bg="#f4f6f7"
    ).grid(
        row=2,
        column=0,
        sticky="w",
        pady=12
    )

    gender_combo = ttk.Combobox(
        form_frame,
        values=[
            "Male",
            "Female",
            "Other"
        ],
        state="readonly",
        width=28,
        font=("Arial", 11)
    )

    gender_combo.grid(
        row=2,
        column=1,
        pady=12,
        padx=15
    )

    # --------------------------------------------------------
    # Memory note
    # --------------------------------------------------------

    tk.Label(
        form_frame,
        text="Memory Note *",
        font=("Arial", 12),
        bg="#f4f6f7"
    ).grid(
        row=3,
        column=0,
        sticky="nw",
        pady=12
    )

    memory_text = tk.Text(
        form_frame,
        width=30,
        height=5,
        font=("Arial", 11),
        relief="flat",
        bg="#ecf0f1"
    )

    memory_text.grid(
        row=3,
        column=1,
        pady=12,
        padx=15
    )

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    def save_relative():

        name = name_entry.get().strip()

        relation = relation_combo.get().strip()

        gender = gender_combo.get().strip()

        memory = memory_text.get(
            "1.0",
            tk.END
        ).strip()

        # Validation

        if not name:

            messagebox.showwarning(
                "Validation",
                "Please enter the relative's name.",
                parent=reg_win
            )

            name_entry.focus()

            return

        if len(name) < 2:

            messagebox.showwarning(
                "Validation",
                "Name must contain at least 2 characters.",
                parent=reg_win
            )

            return

        if not relation:

            messagebox.showwarning(
                "Validation",
                "Please select a relation.",
                parent=reg_win
            )

            return

        if not gender:

            messagebox.showwarning(
                "Validation",
                "Please select gender.",
                parent=reg_win
            )

            return

        if not memory:

            messagebox.showwarning(
                "Validation",
                "Please enter a memory note.",
                parent=reg_win
            )

            return

        if len(memory) < 3:

            messagebox.showwarning(
                "Validation",
                "Memory note is too short.",
                parent=reg_win
            )

            return

        con = None
        cur = None

        try:

            con = dbconnection()

            cur = con.cursor()

            cur.execute(
                """
                INSERT INTO relatives
                (
                    name,
                    relation,
                    gender,
                    memory_note
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    name,
                    relation,
                    gender,
                    memory
                )
            )

            con.commit()

            inserted_id = cur.lastrowid

        except Exception as e:

            if con:

                try:
                    con.rollback()
                except Exception:
                    pass

            messagebox.showerror(
                "Database Error",
                f"Unable to save relative.\n\n{e}",
                parent=reg_win
            )

            return

        finally:

            try:

                if cur:
                    cur.close()

            except Exception:
                pass

            try:

                if con:
                    con.close()

            except Exception:
                pass

        person_samples_dir = os.path.join(
            SAMPLES_DIR,
            str(inserted_id)
        )

        os.makedirs(
            person_samples_dir,
            exist_ok=True
        )

        collect = messagebox.askyesno(
            "Collect Face Samples",
            f"Relative saved successfully.\n\n"
            f"Generated ID: {inserted_id}\n\n"
            f"Do you want to collect 20 face samples now?",
            parent=reg_win
        )

        if collect:

            success = collect_face_samples(
                inserted_id,
                name,
                person_samples_dir,
                required_count=20
            )

            if not success:

                messagebox.showwarning(
                    "Registration Incomplete",
                    "Relative information was saved, "
                    "but 20 face samples were not collected.",
                    parent=reg_win
                )

                return

            trained = train_and_save_embedding(
                inserted_id,
                name,
                person_samples_dir
            )

            if trained:

                messagebox.showinfo(
                    "Registration Complete",
                    f"{name} has been registered successfully.\n\n"
                    f"Relative ID: {inserted_id}\n"
                    f"Face recognition training completed.",
                    parent=reg_win
                )

                name_entry.delete(
                    0,
                    tk.END
                )

                relation_combo.set("")

                gender_combo.set("")

                memory_text.delete(
                    "1.0",
                    tk.END
                )

            else:

                messagebox.showwarning(
                    "Training Failed",
                    "Relative details were saved, "
                    "but face recognition training failed.",
                    parent=reg_win
                )

        else:

            messagebox.showinfo(
                "Saved",
                f"{name} was saved successfully.\n\n"
                f"Relative ID: {inserted_id}\n\n"
                f"Face recognition can be added later.",
                parent=reg_win
            )

            name_entry.delete(
                0,
                tk.END
            )

            relation_combo.set("")

            gender_combo.set("")

            memory_text.delete(
                "1.0",
                tk.END
            )

    ModernButton(
        reg_win,
        text="💾  Save Relative",
        font=("Arial Rounded MT Bold", 12),
        bg="#2e86c1",
        fg="white",
        activeforeground="white",
        relief="flat",
        width=18,
        height=2,
        command=save_relative
    ).pack(
        pady=20
    )


# ============================================================
# MAIN HOME
# ============================================================

def main_home():

    root = tk.Tk()

    root.title(
        "Alzheimer's Recognition & Memory Support System"
    )

    root.geometry(
        "900x600"
    )

    root.resizable(
        False,
        False
    )

    # --------------------------------------------------------
    # Background
    # --------------------------------------------------------

    try:

        bg_image = Image.open(
            "background2.jpg"
        )

        bg_image = bg_image.resize(
            (900, 600),
            Image.Resampling.LANCZOS
        )

        bg_photo = ImageTk.PhotoImage(
            bg_image
        )

        bg_label = tk.Label(
            root,
            image=bg_photo
        )

        bg_label.image = bg_photo

        bg_label.place(
            x=0,
            y=0,
            relwidth=1,
            relheight=1
        )

    except Exception as e:

        print(
            "Background error:",
            e
        )

        root.configure(
            bg="#d6eaf8"
        )

    # --------------------------------------------------------
    # Header
    # --------------------------------------------------------

    header_frame = tk.Frame(
        root,
        bg="#2e86c1"
    )

    header_frame.pack(
        fill="x"
    )

    header_label = tk.Label(
        header_frame,
        text=(
            "Alzheimer's Family Recognition "
            "& Memory Support System"
        ),
        font=("Arial Rounded MT Bold", 20),
        fg="white",
        bg="#2e86c1",
        pady=15
    )

    header_label.pack()

    # --------------------------------------------------------
    # Help Button
    # --------------------------------------------------------

    help_frame = tk.Frame(
        root,
        bg="#ffffff"
    )

    help_frame.pack(
        expand=True
    )

    help_btn = tk.Button(
        help_frame,
        text="🆘 EMERGENCY HELP 🆘",
        font=("Arial Rounded MT Bold", 22),
        bg="#c0392b",
        fg="white",
        activebackground="#922b21",
        activeforeground="white",
        width=18,
        height=2,
        relief="raised",
        bd=5,
        command=trigger_emergency_help
    )

    help_btn.pack()

    # --------------------------------------------------------
    # Caregiver Login
    # --------------------------------------------------------

    def open_login_window():

        login_win = tk.Toplevel(
            root
        )

        login_win.title(
            "Caregiver Login"
        )

        login_win.geometry(
            "430x320"
        )

        login_win.resizable(
            False,
            False
        )

        login_win.configure(
            bg="#f8f9f9"
        )

        tk.Label(
            login_win,
            text="🔐 Caregiver Login",
            font=("Arial Rounded MT Bold", 17),
            bg="#2e86c1",
            fg="white",
            pady=12
        ).pack(
            fill="x"
        )

        form_frame = tk.Frame(
            login_win,
            bg="#f8f9f9"
        )

        form_frame.pack(
            pady=30
        )

        tk.Label(
            form_frame,
            text="User ID",
            font=("Arial", 12),
            bg="#f8f9f9"
        ).grid(
            row=0,
            column=0,
            sticky="w",
            pady=10
        )

        user_entry = tk.Entry(
            form_frame,
            font=("Arial", 12),
            width=28,
            relief="flat",
            bg="#ecf0f1"
        )

        user_entry.grid(
            row=0,
            column=1,
            pady=10,
            padx=10
        )

        tk.Label(
            form_frame,
            text="Password",
            font=("Arial", 12),
            bg="#f8f9f9"
        ).grid(
            row=1,
            column=0,
            sticky="w",
            pady=10
        )

        pass_entry = tk.Entry(
            form_frame,
            font=("Arial", 12),
            width=28,
            relief="flat",
            bg="#ecf0f1",
            show="*"
        )

        pass_entry.grid(
            row=1,
            column=1,
            pady=10,
            padx=10
        )

        def do_login():

            user = user_entry.get().strip()

            password = pass_entry.get()

            if not user:

                messagebox.showwarning(
                    "Validation",
                    "Please enter User ID.",
                    parent=login_win
                )

                return

            if not password:

                messagebox.showwarning(
                    "Validation",
                    "Please enter password.",
                    parent=login_win
                )

                return

            con = None
            cur = None

            try:

                con = dbconnection()

                cur = con.cursor()

                cur.execute(
                    """
                    SELECT userid
                    FROM caregiver
                    WHERE userid=%s
                    AND password=%s
                    """,
                    (
                        user,
                        password
                    )
                )

                row = cur.fetchone()

                if row:

                    messagebox.showinfo(
                        "Login Successful",
                        f"Welcome {user}!",
                        parent=login_win
                    )

                    login_win.destroy()

                    open_register_page(
                        root
                    )

                else:

                    messagebox.showerror(
                        "Login Failed",
                        "Invalid User ID or password.",
                        parent=login_win
                    )

            except Exception as e:

                messagebox.showerror(
                    "Database Error",
                    str(e),
                    parent=login_win
                )

            finally:

                try:

                    if cur:
                        cur.close()

                except Exception:
                    pass

                try:

                    if con:
                        con.close()

                except Exception:
                    pass

        ModernButton(
            login_win,
            text="🔓  Login",
            font=("Arial Rounded MT Bold", 12),
            bg="#2e86c1",
            fg="white",
            relief="flat",
            width=15,
            height=2,
            command=do_login
        ).pack(
            pady=10
        )

    # --------------------------------------------------------
    # Menu
    # --------------------------------------------------------

    menubar = Menu(
        root
    )

    # Account

    account_menu = Menu(
        menubar,
        tearoff=0
    )

    account_menu.add_command(
        label="🔐 Caregiver Login",
        command=open_login_window
    )

    account_menu.add_command(
        label="📷 Live Camera Recognition",
        command=lambda: open_live_camera(root)
    )

    account_menu.add_separator()

    account_menu.add_command(
        label="Exit",
        command=root.quit
    )

    menubar.add_cascade(
        label="Account",
        menu=account_menu
    )

    # Medicine

    medicine_menu = Menu(
        menubar,
        tearoff=0
    )

    medicine_menu.add_command(
        label="➕ Add Medicine Reminder",
        command=lambda: open_add_medicine(root)
    )

    medicine_menu.add_command(
        label="📋 View Medicine List",
        command=lambda: open_view_medicine(root)
    )

    medicine_menu.add_command(
        label="🔊 Activate Medicine Announcer",
        command=start_medicine_announcer
    )

    menubar.add_cascade(
        label="Medicine",
        menu=medicine_menu
    )

    # Cognitive Test

    cognitive_menu = Menu(
        menubar,
        tearoff=0
    )

    cognitive_menu.add_command(
        label="🧠 Progressive Memory Test",
        command=lambda: open_progressive_memory_test(root)
    )

    menubar.add_cascade(
        label="Memory Test",
        menu=cognitive_menu
    )

    root.config(
        menu=menubar
    )

    # --------------------------------------------------------
    # Close handler
    # --------------------------------------------------------

    def close_application():

        try:

            stop_medicine_announcer()

        except Exception:
            pass

        root.destroy()

    root.protocol(
        "WM_DELETE_WINDOW",
        close_application
    )

    root.mainloop()


# ============================================================
# START
# ============================================================

if __name__ == "__main__":

    main_home()