import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector as mq
from datetime import timedelta


# ============================================================
# DATABASE
# ============================================================

def dbconnection():

    return mq.connect(
        host="localhost",
        database="alzimers",
        user="root",
        password="root"
    )


# ============================================================
# TIME FORMAT
# ============================================================

def format_time(value):

    try:

        if isinstance(
            value,
            timedelta
        ):

            total_seconds = int(
                value.total_seconds()
            )

            hour = (
                total_seconds // 3600
            )

            minute = (
                total_seconds % 3600
            ) // 60

            return f"{hour:02d}:{minute:02d}"

        if hasattr(
            value,
            "strftime"
        ):

            return value.strftime(
                "%H:%M"
            )

        return str(value)

    except Exception:

        return str(value)


# ============================================================
# MEDICINE LIST
# ============================================================

def open_view_medicine(root):

    win = tk.Toplevel(
        root
    )

    win.title(
        "Medicine Reminder List"
    )

    win.geometry(
        "650x470"
    )

    win.resizable(
        False,
        False
    )

    win.configure(
        bg="#f4f6f7"
    )

    # --------------------------------------------------------
    # Header
    # --------------------------------------------------------

    tk.Label(
        win,
        text="💊 Medicine Reminder List",
        font=("Arial Rounded MT Bold", 18),
        bg="#2e86c1",
        fg="white",
        pady=14
    ).pack(
        fill="x"
    )

    # --------------------------------------------------------
    # Tree
    # --------------------------------------------------------

    table_frame = tk.Frame(
        win,
        bg="#f4f6f7"
    )

    table_frame.pack(
        fill="both",
        expand=True,
        padx=20,
        pady=20
    )

    columns = (
        "ID",
        "Medicine",
        "Time"
    )

    tree = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings",
        height=13
    )

    tree.heading(
        "ID",
        text="ID"
    )

    tree.heading(
        "Medicine",
        text="Medicine"
    )

    tree.heading(
        "Time",
        text="Time"
    )

    tree.column(
        "ID",
        width=80,
        anchor="center"
    )

    tree.column(
        "Medicine",
        width=300
    )

    tree.column(
        "Time",
        width=150,
        anchor="center"
    )

    scrollbar = ttk.Scrollbar(
        table_frame,
        orient="vertical",
        command=tree.yview
    )

    tree.configure(
        yscrollcommand=scrollbar.set
    )

    tree.pack(
        side="left",
        fill="both",
        expand=True
    )

    scrollbar.pack(
        side="right",
        fill="y"
    )

    # --------------------------------------------------------
    # Load
    # --------------------------------------------------------

    def load_data():

        tree.delete(
            *tree.get_children()
        )

        con = None
        cur = None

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
                ORDER BY time
                """
            )

            rows = cur.fetchall()

            for row in rows:

                tree.insert(
                    "",
                    tk.END,
                    values=(
                        row[0],
                        row[1],
                        format_time(
                            row[2]
                        )
                    )
                )

        except Exception as e:

            messagebox.showerror(
                "Database Error",
                f"Unable to load medicines.\n\n{e}",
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

    # --------------------------------------------------------
    # Delete
    # --------------------------------------------------------

    def delete_selected():

        selected = tree.selection()

        if not selected:

            messagebox.showwarning(
                "Select Medicine",
                "Please select a medicine to delete.",
                parent=win
            )

            return

        item = tree.item(
            selected[0]
        )

        values = item.get(
            "values",
            []
        )

        if not values:

            return

        med_id = values[0]

        medicine_name = values[1]

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete:\n\n"
            f"{medicine_name}?",
            parent=win
        )

        if not confirm:

            return

        con = None
        cur = None

        try:

            con = dbconnection()

            cur = con.cursor()

            cur.execute(
                "DELETE FROM medicine WHERE id=%s",
                (med_id,)
            )

            con.commit()

            if cur.rowcount == 0:

                messagebox.showwarning(
                    "Not Found",
                    "Medicine record was not found.",
                    parent=win
                )

            else:

                messagebox.showinfo(
                    "Deleted",
                    "Medicine reminder deleted successfully.",
                    parent=win
                )

            load_data()

        except Exception as e:

            if con:

                try:
                    con.rollback()
                except Exception:
                    pass

            messagebox.showerror(
                "Delete Error",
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

    # --------------------------------------------------------
    # Buttons
    # --------------------------------------------------------

    button_frame = tk.Frame(
        win,
        bg="#f4f6f7"
    )

    button_frame.pack(
        pady=(0, 20)
    )

    tk.Button(
        button_frame,
        text="🔄 Refresh",
        font=("Arial", 11, "bold"),
        bg="#2e86c1",
        fg="white",
        activebackground="#1b4f72",
        activeforeground="white",
        relief="flat",
        width=13,
        command=load_data
    ).pack(
        side="left",
        padx=8
    )

    tk.Button(
        button_frame,
        text="🗑 Delete Selected",
        font=("Arial", 11, "bold"),
        bg="#c0392b",
        fg="white",
        activebackground="#922b21",
        activeforeground="white",
        relief="flat",
        width=16,
        command=delete_selected
    ).pack(
        side="left",
        padx=8
    )

    load_data()