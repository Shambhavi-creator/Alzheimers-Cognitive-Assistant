import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector as mq


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DB_HOST = "localhost"
DB_NAME = "alzimers"
DB_USER = "root"
DB_PASSWORD = "root"


def dbconnection():

    return mq.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )


# ============================================================
# ADD MEDICINE WINDOW
# ============================================================

def open_add_medicine(root):

    win = tk.Toplevel(root)

    win.title(
        "Add Medicine Reminder"
    )

    win.geometry(
        "500x470"
    )

    win.resizable(
        False,
        False
    )

    win.configure(
        bg="#f4f6f7"
    )

    # Keep window above parent
    win.transient(root)

    # ========================================================
    # HEADER
    # ========================================================

    header = tk.Label(
        win,
        text="💊  Add Medicine Reminder",
        font=("Arial Rounded MT Bold", 18),
        bg="#2e86c1",
        fg="white",
        pady=14
    )

    header.pack(
        fill="x"
    )

    # ========================================================
    # INFORMATION LABEL
    # ========================================================

    info_label = tk.Label(
        win,
        text=(
            "Add a medicine and the time when it should be taken."
        ),
        font=("Arial", 10),
        bg="#f4f6f7",
        fg="#566573"
    )

    info_label.pack(
        pady=(18, 5)
    )

    # ========================================================
    # FORM FRAME
    # ========================================================

    frame = tk.Frame(
        win,
        bg="#f4f6f7"
    )

    frame.pack(
        pady=15
    )

    # ========================================================
    # MEDICINE NAME
    # ========================================================

    tk.Label(
        frame,
        text="Medicine Name *",
        font=("Arial", 12, "bold"),
        bg="#f4f6f7",
        fg="#2c3e50"
    ).grid(
        row=0,
        column=0,
        sticky="w",
        pady=14
    )

    name_entry = tk.Entry(
        frame,
        width=28,
        font=("Arial", 12),
        relief="flat",
        bg="#ffffff",
        bd=5
    )

    name_entry.grid(
        row=0,
        column=1,
        pady=14,
        padx=15
    )

    # ========================================================
    # TIME
    # ========================================================

    tk.Label(
        frame,
        text="Reminder Time *",
        font=("Arial", 12, "bold"),
        bg="#f4f6f7",
        fg="#2c3e50"
    ).grid(
        row=1,
        column=0,
        sticky="w",
        pady=14
    )

    time_frame = tk.Frame(
        frame,
        bg="#f4f6f7"
    )

    time_frame.grid(
        row=1,
        column=1,
        sticky="w",
        pady=14,
        padx=15
    )

    # ========================================================
    # HOUR
    # ========================================================

    hour_var = tk.StringVar(
        value="08"
    )

    hour_spin = tk.Spinbox(
        time_frame,
        from_=1,
        to=12,
        width=4,
        textvariable=hour_var,
        format="%02.0f",
        font=("Arial", 12),
        justify="center"
    )

    hour_spin.pack(
        side="left"
    )

    # ========================================================
    # COLON
    # ========================================================

    tk.Label(
        time_frame,
        text=":",
        font=("Arial Rounded MT Bold", 14),
        bg="#f4f6f7",
        fg="#2c3e50"
    ).pack(
        side="left",
        padx=3
    )

    # ========================================================
    # MINUTE
    # ========================================================

    minute_var = tk.StringVar(
        value="00"
    )

    minute_spin = tk.Spinbox(
        time_frame,
        from_=0,
        to=59,
        width=4,
        textvariable=minute_var,
        format="%02.0f",
        font=("Arial", 12),
        justify="center"
    )

    minute_spin.pack(
        side="left"
    )

    # ========================================================
    # AM / PM
    # ========================================================

    ampm_var = tk.StringVar(
        value="AM"
    )

    ampm_combo = ttk.Combobox(
        time_frame,
        textvariable=ampm_var,
        values=[
            "AM",
            "PM"
        ],
        state="readonly",
        width=5,
        font=("Arial", 11)
    )

    ampm_combo.pack(
        side="left",
        padx=8
    )

    # ========================================================
    # PREVIEW
    # ========================================================

    preview_label = tk.Label(
        win,
        text="Reminder: 08:00 AM",
        font=("Arial Rounded MT Bold", 12),
        bg="#d5f5e3",
        fg="#196f3d",
        padx=15,
        pady=8
    )

    preview_label.pack(
        pady=8
    )

    # ========================================================
    # UPDATE TIME PREVIEW
    # ========================================================

    def update_preview(*args):

        try:

            hour = int(
                hour_var.get()
            )

            minute = int(
                minute_var.get()
            )

            ampm = ampm_var.get()

            if (
                hour < 1
                or hour > 12
                or minute < 0
                or minute > 59
            ):

                preview_label.config(
                    text="Invalid time"
                )

                return

            preview_label.config(
                text=(
                    f"Reminder: "
                    f"{hour:02d}:"
                    f"{minute:02d} "
                    f"{ampm}"
                )
            )

        except Exception:

            preview_label.config(
                text="Invalid time"
            )

    hour_var.trace_add(
        "write",
        update_preview
    )

    minute_var.trace_add(
        "write",
        update_preview
    )

    ampm_var.trace_add(
        "write",
        update_preview
    )

    # ========================================================
    # SAVE BUTTON STATE
    # ========================================================

    saving = False

    # ========================================================
    # SAVE MEDICINE
    # ========================================================

    def save_medicine():

        nonlocal saving

        if saving:

            return

        # ----------------------------------------------------
        # Medicine name validation
        # ----------------------------------------------------

        name = name_entry.get().strip()

        if not name:

            messagebox.showwarning(
                "Validation Error",
                "Please enter the medicine name.",
                parent=win
            )

            name_entry.focus()

            return

        if len(name) < 2:

            messagebox.showwarning(
                "Validation Error",
                "Medicine name must contain at least 2 characters.",
                parent=win
            )

            name_entry.focus()

            return

        if len(name) > 150:

            messagebox.showwarning(
                "Validation Error",
                "Medicine name cannot exceed 150 characters.",
                parent=win
            )

            return

        # ----------------------------------------------------
        # Time validation
        # ----------------------------------------------------

        try:

            hour = int(
                hour_var.get()
            )

            minute = int(
                minute_var.get()
            )

        except ValueError:

            messagebox.showwarning(
                "Invalid Time",
                "Please enter a valid hour and minute.",
                parent=win
            )

            return

        if hour < 1 or hour > 12:

            messagebox.showwarning(
                "Invalid Hour",
                "Hour must be between 1 and 12.",
                parent=win
            )

            return

        if minute < 0 or minute > 59:

            messagebox.showwarning(
                "Invalid Minute",
                "Minute must be between 00 and 59.",
                parent=win
            )

            return

        ampm = ampm_var.get().strip().upper()

        if ampm not in (
            "AM",
            "PM"
        ):

            messagebox.showwarning(
                "Invalid Time",
                "Please select AM or PM.",
                parent=win
            )

            return

        # ----------------------------------------------------
        # Convert to 24-hour format
        # ----------------------------------------------------

        hour_24 = hour

        if ampm == "AM":

            if hour == 12:

                hour_24 = 0

        else:

            if hour != 12:

                hour_24 = hour + 12

        time_value = (
            f"{hour_24:02d}:"
            f"{minute:02d}:00"
        )

        display_time = (
            f"{hour:02d}:"
            f"{minute:02d} "
            f"{ampm}"
        )

        # ----------------------------------------------------
        # Database
        # ----------------------------------------------------

        con = None
        cur = None

        saving = True

        save_button.config(
            state="disabled",
            text="Saving..."
        )

        try:

            con = dbconnection()

            cur = con.cursor()

            # ------------------------------------------------
            # Check exact duplicate
            # ------------------------------------------------

            cur.execute(
                """
                SELECT id
                FROM medicine
                WHERE LOWER(TRIM(medicine_name))
                      = LOWER(TRIM(%s))
                AND time = %s
                """,
                (
                    name,
                    time_value
                )
            )

            duplicate = cur.fetchone()

            if duplicate:

                messagebox.showwarning(
                    "Duplicate Reminder",
                    (
                        f"The medicine '{name}' "
                        f"already has a reminder at "
                        f"{display_time}."
                    ),
                    parent=win
                )

                return

            # ------------------------------------------------
            # Insert
            # ------------------------------------------------

            cur.execute(
                """
                INSERT INTO medicine
                (
                    medicine_name,
                    time
                )
                VALUES
                (
                    %s,
                    %s
                )
                """,
                (
                    name,
                    time_value
                )
            )

            con.commit()

            messagebox.showinfo(
                "Success",
                (
                    "Medicine reminder added successfully.\n\n"
                    f"Medicine: {name}\n"
                    f"Time: {display_time}"
                ),
                parent=win
            )

            # Clear form

            name_entry.delete(
                0,
                tk.END
            )

            hour_var.set(
                "08"
            )

            minute_var.set(
                "00"
            )

            ampm_var.set(
                "AM"
            )

            name_entry.focus()

        except mq.Error as e:

            if con:

                try:
                    con.rollback()
                except Exception:
                    pass

            messagebox.showerror(
                "Database Error",
                (
                    "Unable to save medicine reminder.\n\n"
                    f"{e}"
                ),
                parent=win
            )

        except Exception as e:

            if con:

                try:
                    con.rollback()
                except Exception:
                    pass

            messagebox.showerror(
                "Unexpected Error",
                str(e),
                parent=win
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

            saving = False

            try:

                save_button.config(
                    state="normal",
                    text="💾  Save Reminder"
                )

            except Exception:
                pass

    # ========================================================
    # SAVE BUTTON
    # ========================================================

    save_button = tk.Button(
        win,
        text="💾  Save Reminder",
        font=("Arial Rounded MT Bold", 12),
        bg="#2e86c1",
        fg="white",
        activebackground="#1b4f72",
        activeforeground="white",
        relief="flat",
        width=20,
        height=2,
        cursor="hand2",
        command=save_medicine
    )

    save_button.pack(
        pady=18
    )

    # ========================================================
    # CANCEL BUTTON
    # ========================================================

    tk.Button(
        win,
        text="Cancel",
        font=("Arial", 10),
        bg="#7f8c8d",
        fg="white",
        activebackground="#616a6b",
        activeforeground="white",
        relief="flat",
        width=12,
        cursor="hand2",
        command=win.destroy
    ).pack(
        pady=(0, 15)
    )

    # ========================================================
    # ENTER KEY
    # ========================================================

    win.bind(
        "<Return>",
        lambda event: save_medicine()
    )

    # ========================================================
    # ESCAPE KEY
    # ========================================================

    win.bind(
        "<Escape>",
        lambda event: win.destroy()
    )

    name_entry.focus()