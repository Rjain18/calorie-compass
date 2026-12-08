"""CustomTkinter GUI for creating and viewing user profiles."""

import customtkinter as ctk
from tkinter import messagebox

from .database import init_db, save_profile, get_all_profiles, delete_profile
from .models import UserProfile, validate_profile


# Column configuration for the profiles list: (key, label, width)
COLUMNS = [
    ("id", "ID", 40),
    ("name", "Name", 150),
    ("weight", "Weight (kg)", 80),
    ("height", "Height (cm)", 85),
    ("age", "Age", 50),
    ("bmi", "BMI", 60),
    ("created", "Created At", 140),
]

# BMI category -> text color
BMI_CATEGORY_COLORS = {
    "Underweight": "#3B82F6",    # blue
    "Normal weight": "#10B981",  # green
    "Overweight": "#F59E0B",     # amber
    "Obese": "#EF4444",          # red
    "Unknown": "#9CA3AF",        # gray
}


class ProfileApp:
    def __init__(self, root: ctk.CTk) -> None:
        self.root = root
        self.root.title("Calorie Compass — Profile Creator")
        self.root.geometry("720x720")
        self.root.resizable(False, False)

        self._build_ui()
        init_db()
        self.refresh_profiles()

    # ------------------------------------------------------------------ #
    # UI construction
    # ------------------------------------------------------------------ #
    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self.root, fg_color="transparent")
        container.pack(fill=ctk.BOTH, expand=True, padx=24, pady=24)

        # App title
        title = ctk.CTkLabel(
            container,
            text="Calorie Compass",
            font=ctk.CTkFont(size=26, weight="bold"),
        )
        title.pack(anchor="w", pady=(0, 4))
        subtitle = ctk.CTkLabel(
            container,
            text="Create and manage your health profiles locally.",
            font=ctk.CTkFont(size=13),
            text_color=("gray60", "gray50"),
        )
        subtitle.pack(anchor="w", pady=(0, 20))

        # --- Input form ------------------------------------------------ #
        form = ctk.CTkFrame(container, corner_radius=14)
        form.pack(fill=ctk.X, pady=(0, 16))

        form_title = ctk.CTkLabel(
            form, text="New Profile", font=ctk.CTkFont(size=16, weight="bold")
        )
        form_title.pack(anchor="w", padx=20, pady=(16, 12))

        self.name_var = ctk.StringVar()
        self.weight_var = ctk.StringVar()
        self.height_var = ctk.StringVar()
        self.age_var = ctk.StringVar()

        fields = [
            ("Name (full name):", self.name_var),
            ("Weight (kg):", self.weight_var),
            ("Height (cm):", self.height_var),
            ("Age (years):", self.age_var),
        ]

        self.entries = []
        for label_text, var in fields:
            row = ctk.CTkFrame(form, fg_color="transparent")
            row.pack(fill=ctk.X, padx=20, pady=5)
            ctk.CTkLabel(row, text=label_text, width=150, anchor="w").pack(side=ctk.LEFT)
            entry = ctk.CTkEntry(row, textvariable=var, width=230)
            entry.pack(side=ctk.LEFT, padx=(8, 0))
            self.entries.append(entry)

        ctk.CTkButton(
            form,
            text="Create Profile",
            command=self.create_profile,
            height=36,
            corner_radius=8,
        ).pack(pady=(14, 16), padx=20)

        # --- Status label --------------------------------------------- #
        self.status_var = ctk.StringVar(value="")
        self.status_label = ctk.CTkLabel(
            container, textvariable=self.status_var, font=ctk.CTkFont(size=13)
        )
        self.status_label.pack(pady=(0, 14))

        # --- Existing profiles list ----------------------------------- #
        list_frame = ctk.CTkFrame(container, corner_radius=14)
        list_frame.pack(fill=ctk.BOTH, expand=True)

        list_title = ctk.CTkLabel(
            list_frame, text="Saved Profiles", font=ctk.CTkFont(size=16, weight="bold")
        )
        list_title.pack(anchor="w", padx=18, pady=(14, 8))

        self.scrollable = ctk.CTkScrollableFrame(list_frame, corner_radius=10)
        self.scrollable.pack(fill=ctk.BOTH, expand=True, padx=18, pady=(0, 14))

        # --- Action buttons ------------------------------------------- #
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(fill=ctk.X, pady=(6, 0))
        ctk.CTkButton(
            btn_frame, text="Refresh", command=self.refresh_profiles,
            fg_color="transparent", border_width=1, height=32, corner_radius=8,
        ).pack(side=ctk.LEFT)
        ctk.CTkButton(
            btn_frame, text="Clear Status", command=self.clear_status,
            fg_color="transparent", border_width=1, height=32, corner_radius=8,
        ).pack(side=ctk.LEFT, padx=(10, 0))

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
        self.status_label.configure(text_color=("#2E8B57", "#4CAF50"))
        self.refresh_profiles()

    def refresh_profiles(self) -> None:
        """Reload the profiles list from the database."""
        # Clear existing rows
        for widget in self.scrollable.winfo_children():
            widget.destroy()

        # Header row
        header = ctk.CTkFrame(self.scrollable, fg_color="transparent")
        header.pack(fill=ctk.X, pady=(0, 6))
        for col_key, col_label, width in COLUMNS:
            ctk.CTkLabel(
                header, text=col_label, width=width, anchor="w",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=("gray50", "gray60"),
            ).pack(side=ctk.LEFT, padx=(2, 0))
        ctk.CTkLabel(header, text="Action", width=70, anchor="w",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=("gray50", "gray60")).pack(side=ctk.LEFT, padx=(10, 0))

        # Data rows
        profiles = get_all_profiles()
        for profile in profiles:
            self._add_profile_row(profile)

        if not profiles:
            empty = ctk.CTkLabel(
                self.scrollable,
                text="No profiles yet. Create your first profile above!",
                text_color=("gray60", "gray50"),
            )
            empty.pack(pady=30)

    def _add_profile_row(self, profile: UserProfile) -> None:
        """Add a single profile row to the scrollable list."""
        row = ctk.CTkFrame(self.scrollable, corner_radius=10)
        row.pack(fill=ctk.X, pady=3)

        bmi_value = f"{profile.bmi:.2f}" if profile.bmi is not None else "—"
        created = profile.created_at[:16].replace("T", " ") if profile.created_at else ""

        values = [
            str(profile.id),
            profile.name,
            str(profile.weight),
            str(profile.height),
            str(profile.age),
            bmi_value,
            created,
        ]

        for (col_key, col_label, width), value in zip(COLUMNS, values):
            if col_key == "bmi":
                cat = profile.bmi_category if profile.bmi is not None else "Unknown"
                color = BMI_CATEGORY_COLORS.get(cat, "#9CA3AF")
                ctk.CTkLabel(
                    row, text=value, width=width, anchor="w",
                    text_color=color, font=ctk.CTkFont(size=12, weight="bold"),
                ).pack(side=ctk.LEFT, padx=(2, 0))
            else:
                ctk.CTkLabel(
                    row, text=value, width=width, anchor="w",
                    font=ctk.CTkFont(size=12),
                ).pack(side=ctk.LEFT, padx=(2, 0))

        ctk.CTkButton(
            row, text="Delete", width=70, height=28,
            fg_color="#EF4444", hover_color="#DC2626",
            command=lambda pid=profile.id, pname=profile.name: self.delete_profile_row(pid, pname),
        ).pack(side=ctk.LEFT, padx=(12, 0))

    def delete_profile_row(self, profile_id: int, name: str) -> None:
        """Delete a single profile after confirmation."""
        confirm = messagebox.askyesno(
            "Confirm delete", f"Are you sure you want to delete the profile for '{name}'?"
        )
        if not confirm:
            return

        if delete_profile(profile_id):
            self.status_var.set(f"Deleted profile for {name}")
            self.status_label.configure(text_color=("#EF4444", "#F87171"))
            self.refresh_profiles()
        else:
            messagebox.showerror("Error", "Profile could not be deleted.")

    def clear_status(self) -> None:
        """Clear the status message."""
        self.status_var.set("")

    def _clear_form(self) -> None:
        """Clear all input fields."""
        self.name_var.set("")
        self.weight_var.set("")
        self.height_var.set("")
        self.age_var.set("")
