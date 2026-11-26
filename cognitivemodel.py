import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import os
import random
import threading
import pyttsx3


# ============================================================
# CONFIGURATION
# ============================================================

IMAGE_FOLDER = "images"

TOTAL_QUESTIONS = 10

WINDOW_SIZE = "700x600"


# ============================================================
# MEMORY TEST
# ============================================================

class MemoryTestApp:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "Progressive Memory Test"
        )

        self.root.geometry(
            WINDOW_SIZE
        )

        self.root.resizable(
            False,
            False
        )

        self.root.configure(
            bg="#f0f4f8"
        )

        self.engine = pyttsx3.init()

        self.engine.setProperty(
            "rate",
            150
        )

        self.images = self.load_images()

        if len(self.images) < 3:

            messagebox.showerror(
                "Insufficient Images",
                "At least 3 images are required "
                "to conduct the memory test.",
                parent=self.root
            )

            self.root.destroy()

            return

        random.shuffle(
            self.images
        )

        self.total_questions = min(
            TOTAL_QUESTIONS,
            len(self.images)
        )

        self.images = self.images[
            :self.total_questions
        ]

        self.index = 0

        self.score = 0

        self.correct = 0

        self.wrong = 0

        self.answer_locked = False

        self.create_ui()

        self.load_question()

    # ========================================================
    # TTS
    # ========================================================

    def speak(self, text):

        def worker():

            try:

                engine = pyttsx3.init()

                engine.setProperty(
                    "rate",
                    150
                )

                engine.say(
                    text
                )

                engine.runAndWait()

                engine.stop()

            except Exception as e:

                print(
                    "TTS Error:",
                    e
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # ========================================================
    # LOAD IMAGES
    # ========================================================

    def load_images(self):

        if not os.path.exists(
            IMAGE_FOLDER
        ):

            messagebox.showerror(
                "Images Folder Missing",
                f"Folder '{IMAGE_FOLDER}' was not found.",
                parent=self.root
            )

            return []

        files = []

        for filename in os.listdir(
            IMAGE_FOLDER
        ):

            if filename.lower().endswith(
                (
                    ".png",
                    ".jpg",
                    ".jpeg"
                )
            ):

                files.append(
                    filename
                )

        return files

    # ========================================================
    # UI
    # ========================================================

    def create_ui(self):

        self.title_lbl = tk.Label(
            self.root,
            text="🧠 Memory Recognition Test",
            font=("Arial Rounded MT Bold", 19),
            bg="#f0f4f8",
            fg="#1f2937"
        )

        self.title_lbl.pack(
            pady=15
        )

        self.img_label = tk.Label(
            self.root,
            bg="#ffffff",
            relief="solid",
            bd=1
        )

        self.img_label.pack(
            pady=10
        )

        self.option_frame = tk.Frame(
            self.root,
            bg="#f0f4f8"
        )

        self.option_frame.pack(
            pady=15
        )

        self.status_lbl = tk.Label(
            self.root,
            text="",
            font=("Arial", 12, "bold"),
            bg="#f0f4f8",
            fg="#374151"
        )

        self.status_lbl.pack(
            pady=5
        )

        self.progress_lbl = tk.Label(
            self.root,
            text="",
            font=("Arial", 10),
            bg="#f0f4f8",
            fg="#6b7280"
        )

        self.progress_lbl.pack()

    # ========================================================
    # LOAD QUESTION
    # ========================================================

    def load_question(self):

        if self.index >= self.total_questions:

            self.show_result()

            return

        self.answer_locked = False

        for widget in self.option_frame.winfo_children():

            widget.destroy()

        image_file = self.images[
            self.index
        ]

        answer = os.path.splitext(
            image_file
        )[0]

        image_path = os.path.join(
            IMAGE_FOLDER,
            image_file
        )

        try:

            img = Image.open(
                image_path
            )

            img = img.convert(
                "RGB"
            )

            img.thumbnail(
                (280, 280)
            )

            self.tk_img = ImageTk.PhotoImage(
                img
            )

            self.img_label.config(
                image=self.tk_img
            )

        except Exception as e:

            messagebox.showerror(
                "Image Error",
                f"Unable to load image.\n\n{e}",
                parent=self.root
            )

            self.index += 1

            self.load_question()

            return

        options = self.generate_options(
            answer
        )

        for opt in options:

            btn = tk.Button(
                self.option_frame,
                text=opt,
                font=("Arial", 12, "bold"),
                width=20,
                bg="#3b82f6",
                fg="white",
                activebackground="#2563eb",
                activeforeground="white",
                relief="flat",
                cursor="hand2",
                command=lambda o=opt:
                self.check_answer(
                    o,
                    answer
                )
            )

            btn.pack(
                pady=5
            )

        self.status_lbl.config(
            text=(
                f"Question {self.index + 1} "
                f"of {self.total_questions}"
            )
        )

        self.progress_lbl.config(
            text=(
                f"Correct: {self.correct}   "
                f"Wrong: {self.wrong}"
            )
        )

        self.root.update_idletasks()

        self.root.after(
            500,
            lambda: self.speak(
                "Identify the image. "
                f"The options are "
                f"{options[0]}, "
                f"{options[1]}, "
                f"and {options[2]}."
            )
        )

    # ========================================================
    # OPTIONS
    # ========================================================

    def generate_options(
        self,
        correct
    ):

        available_wrong = [
            os.path.splitext(f)[0]
            for f in self.images
            if os.path.splitext(f)[0] != correct
        ]

        if len(available_wrong) < 2:

            return [
                correct
            ]

        wrong_options = random.sample(
            available_wrong,
            2
        )

        options = wrong_options + [
            correct
        ]

        random.shuffle(
            options
        )

        return options

    # ========================================================
    # ANSWER
    # ========================================================

    def check_answer(
        self,
        selected,
        correct
    ):

        if self.answer_locked:

            return

        self.answer_locked = True

        if selected == correct:

            self.score += 1

            self.correct += 1

            self.speak(
                "Correct answer."
            )

        else:

            self.wrong += 1

            self.speak(
                "Wrong answer. "
                f"The correct answer is {correct}."
            )

            messagebox.showwarning(
                "Incorrect Answer",
                f"Correct answer:\n\n{correct}",
                parent=self.root
            )

        self.index += 1

        self.root.after(
            500,
            self.load_question
        )

    # ========================================================
    # RESULT
    # ========================================================

    def show_result(self):

        for widget in self.root.winfo_children():

            widget.destroy()

        self.speak(
            "Test completed. "
            "Displaying your results."
        )

        percentage = (
            self.score /
            self.total_questions
        ) * 100

        result_text = (
            "🎉 TEST COMPLETED!\n\n"
            f"Total Images: {self.total_questions}\n\n"
            f"Correct Answers: {self.correct}\n"
            f"Wrong Answers: {self.wrong}\n\n"
            f"Score: {self.score} / "
            f"{self.total_questions}\n\n"
            f"Accuracy: {percentage:.1f}%"
        )

        result_lbl = tk.Label(
            self.root,
            text=result_text,
            font=("Arial Rounded MT Bold", 15),
            bg="#f0f4f8",
            fg="#065f46",
            justify="center"
        )

        result_lbl.pack(
            expand=True
        )

        tk.Button(
            self.root,
            text="Close",
            font=("Arial", 11, "bold"),
            bg="#34495e",
            fg="white",
            relief="flat",
            width=12,
            command=self.root.destroy
        ).pack(
            pady=20
        )


# ============================================================
# OPEN TEST
# ============================================================

def open_progressive_memory_test(parent):

    window = tk.Toplevel(
        parent
    )

    window.title(
        "Progressive Memory Test"
    )

    window.geometry(
        WINDOW_SIZE
    )

    window.resizable(
        False,
        False
    )

    MemoryTestApp(
        window
    )