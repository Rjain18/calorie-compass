"""Tkinter GUI for creating and viewing user profiles."""

import tkinter as tk
from tkinter import ttk, messagebox

from .database import init_db, save_profile, get_all_profiles, delete_profile
from .models import UserProfile, validate_profile


class ProfileApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Calorie Compass — Profile Creator")
        self.root.geometry("520x560")
        self.root.resizable(False, False)

        self._build_ui()
        init_db()
        self.refresh_profiles()

    # ------------------------------------------------------------------ #
    # UI construction
    # ------------------------------------------------------------------ #
    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding="20")
        container.pack(fill=tk.BOTH, expand=True)

        # --- Input form ------------------------------------------------ #
        form = ttk.LabelFrame(container, text="New Profile", padding="15")
        form.pack(fill=tk.X, pady=(0, 15))

        self.name_var = tk.StringVar()
        self.weight_var = tk.StringVar()
        self.height_var = tk.StringVar()
        self.age_var = tk.StringVar()

        fields = [
            ("Name (full name):", self.name_var),
            ("Weight (kg):", self.weight_var),
            ("Height (cm):", self.height_var),
            ("Age (years):", self.age_var),
        ]

        self.entries = []
        for label_text, var in fields:
            row = ttk.Frame(form)
            row.pack(fill=tk.X, pady=6)
            ttk.Label(row, text=label_text, width=22).pack(side=tk.LEFT)
            entry = ttk.Entry(row, textvariable=var, width=30)
            entry.pack(side=tk.LEFT, padx=(8, 0))
            self.entries.append(entry)

        ttk.Button(
            form, text="Create Profile", command=self.create_profile
        ).pack(pady=(15, 0))

        # --- Status label --------------------------------------------- #
        self.status_var = tk.StringVar(value="")
        self.status_label = ttk.Label(
            container, textvariable=self.status_var, foreground="green"
        )
        self.status_label.pack(pady=(0, 10))

        # --- Existing profiles list ----------------------------------- #
        list_frame = ttk.LabelFrame(container, text="Saved Profiles", padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("id", "name", "weight", "height", "age", "bmi", "created")
        self.tree = ttk.Treeview(
            list_frame, columns=columns, show="headings", height=8
        )

        headings = {
            "id": "ID",
            "name": "Name",
            "weight": "Weight (kg)",
            "height": "Height (cm)",
            "age": "Age",
            "bmi": "BMI",
            "created": "Created At",
        }
        widths = {"id": 35, "name": 140, "weight": 80, "height": 85, "age": 50, "bmi": 60, "created": 150}

        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor=tk.CENTER if col != "name" else tk.W)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # --- Delete button -------------------------------------------- #
        btn_frame = ttk.Frame(container)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(
            btn_frame, text="Delete Selected", command=self.delete_selected
        ).pack(side=tk.LEFT)
        ttk.Button(
            btn_frame, text="Refresh", command=self.refresh_profiles
        ).pack(side=tk.LEFT, padx=(10, 0))

    # ------------------------------------------------------------------ #
    # Actions
    # ------------------------------------------------------------------ #
    def create_profile(self) -> None:
        """Read form inputs, validate, save to SQLite, and refresh list."""
        name = self.name_var.get().strip()
        try:
            weight = float(self.weight_var.get())
            height = float(self.height_var.get())
            age = int(self.age_var.get())
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter valid numbers for weight, height, and age.")
            return

        is_valid, error = validate_profile(name, weight, height, age)
        if not is_valid:
            messagebox.showerror("Invalid input", error)
            return

        profile = UserProfile(
            name=name,
            weight=weight,
            height=height,
            age=age,
        )
        profile.bmi = profile.calculate_bmi()

        try:
            save_profile(profile)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Database error", f"Could not save profile: {exc}")
            return

        self._clear_form()
        self.status_var.set(f"Profile created for {name} (BMI: {profile.bmi})")
        self.refresh_profiles()

    def refresh_profiles(self) -> None:
        """Reload the profiles list from the database."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        for profile in get_all_profiles():
            self.tree.insert(
                "",
                tk.END,
                values=(
                    profile.id,
                    profile.name,
                    profile.weight,
                    profile.height,
                    profile.age,
                    profile.bmi if profile.bmi is not None else "—",
                    profile.created_at,
                ),
            )

    def delete_selected(self) -> None:
        """Delete the currently selected profile."""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("No selection", "Please select a profile to delete.")
            return

        item = self.tree.item(selection[0])
        profile_id = item["values"][0]
        name = item["values"][1]

        confirm = messagebox.askyesno(
            "Confirm delete", f"Are you sure you want to delete the profile for '{name}'?"
        )
        if not confirm:
            return

        if delete_profile(profile_id):
            self.status_var.set(f"Deleted profile for {name}")
            self.refresh_profiles()
        else:
            messagebox.showerror("Error", "Profile could not be deleted.")

    def _clear_form(self) -> None:
        """Clear all input fields."""
        self.name_var.set("")
        self.weight_var.set("")
        self.height_var.set("")
        self.age_var.set("")