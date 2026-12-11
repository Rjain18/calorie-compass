"""CustomTkinter GUI for profiles and daily weight logging with graphing."""

from __future__ import annotations

import threading
from datetime import date, datetime
from tkinter import messagebox

import customtkinter as ctk
import matplotlib

matplotlib.use("TkAgg")
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from .database import delete_profile, get_all_profiles, init_db, save_profile
from .food_service import FoodService
from .models import FoodProduct, UserProfile, validate_profile
from .weight_logger import (
    get_most_recent_weight,
    get_profile_weight_history,
    log_daily_weight,
    remove_weight_log,
)

# Column configuration for the profiles list: (key, label, width)
COLUMNS = [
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
        self.root.title("Calorie Compass")
        self.root.geometry("900x950")
        self.root.resizable(True, True)

        # Matplotlib graph state (kept referenced so it isn't garbage-collected).
        self.weight_fig = None
        self.weight_canvas = None

        # Open Food Facts lookup service (never raises to the GUI).
        self.food_service = FoodService()

        self._build_ui()
        init_db()
        self.refresh_profiles()
        self._refresh_profile_selector()
        self._refresh_weight_logs()
        self._refresh_weight_graph()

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
            text="Profiles, BMI, and daily weight logging — all stored locally.",
            font=ctk.CTkFont(size=13),
            text_color=("gray60", "gray50"),
        )
        subtitle.pack(anchor="w", pady=(0, 20))

        # Tab view: Profiles | Weight Log | Food Search
        self.tabview = ctk.CTkTabview(container, corner_radius=12)
        self.tabview.pack(fill=ctk.BOTH, expand=True)
        self.tab_profiles = self.tabview.add("Profiles")
        self.tab_weight = self.tabview.add("Weight Log")
        self.tab_food = self.tabview.add("Food Search")

        self._build_profiles_tab()
        self._build_weight_tab()
        self._build_food_tab()

    # ------------------------------------------------------------------ #
    # Profiles tab
    # ------------------------------------------------------------------ #
    def _build_profiles_tab(self) -> None:
        tab = self.tab_profiles

        # --- Input form ------------------------------------------------ #
        form = ctk.CTkFrame(tab, corner_radius=14)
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
            ("Name:", self.name_var, None),
            ("Weight (kg):", self.weight_var, "decimal"),
            ("Height (cm):", self.height_var, "decimal"),
            ("Age (years):", self.age_var, "int"),
        ]

        self.entries = []
        for label_text, var, numeric in fields:
            row = ctk.CTkFrame(form, fg_color="transparent")
            row.pack(fill=ctk.X, padx=20, pady=5)
            ctk.CTkLabel(row, text=label_text, width=150, anchor="w").pack(side=ctk.LEFT)
            entry = ctk.CTkEntry(row, textvariable=var, width=230)
            entry.pack(side=ctk.LEFT, padx=(8, 0))
            if numeric is not None:
                var.trace_add(
                    "write", lambda *args, v=var, nt=numeric: self._filter_numeric(v, nt)
                )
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
            tab, textvariable=self.status_var, font=ctk.CTkFont(size=13)
        )
        self.status_label.pack(pady=(0, 14))

        # --- Existing profiles list ----------------------------------- #
        list_frame = ctk.CTkFrame(tab, corner_radius=14)
        list_frame.pack(fill=ctk.BOTH, expand=True)

        list_title = ctk.CTkLabel(
            list_frame, text="Saved Profiles", font=ctk.CTkFont(size=16, weight="bold")
        )
        list_title.pack(anchor="w", padx=18, pady=(14, 8))

        self.scrollable = ctk.CTkScrollableFrame(list_frame, corner_radius=10)
        self.scrollable.pack(fill=ctk.BOTH, expand=True, padx=18, pady=(0, 14))

    # ------------------------------------------------------------------ #
    # Weight Log tab
    # ------------------------------------------------------------------ #
    def _build_weight_tab(self) -> None:
        tab = self.tab_weight

        # --- Profile selector ----------------------------------------- #
        sel_frame = ctk.CTkFrame(tab, corner_radius=12)
        sel_frame.pack(fill=ctk.X, pady=(0, 14))

        ctk.CTkLabel(
            sel_frame, text="Profile:", font=ctk.CTkFont(size=13, weight="bold")
        ).pack(side=ctk.LEFT, padx=16, pady=12)

        self.profile_selector = ctk.CTkOptionMenu(
            sel_frame, values=["No profiles"], width=220,
            command=self._on_profile_selected,
        )
        self.profile_selector.pack(side=ctk.LEFT, padx=(8, 16), pady=12)
        self.profile_name_to_id: dict[str, int] = {}

        ctk.CTkButton(
            sel_frame, text="Refresh profiles", command=self._refresh_profile_selector,
            fg_color="transparent", border_width=1, height=30, corner_radius=8,
            text_color=("gray10", "white"),
        ).pack(side=ctk.LEFT, padx=(0, 16), pady=12)

        # --- Log weight form ------------------------------------------ #
        form = ctk.CTkFrame(tab, corner_radius=12)
        form.pack(fill=ctk.X, pady=(0, 14))

        ctk.CTkLabel(
            form, text="Log Weight", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w", padx=18, pady=(14, 10))

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill=ctk.X, padx=18, pady=(0, 14))

        self.weight_date_var = ctk.StringVar(value=date.today().strftime("%d-%m-%Y"))
        self.weight_value_var = ctk.StringVar()

        ctk.CTkLabel(row, text="Date (DD-MM-YYYY):", width=150, anchor="w").pack(side=ctk.LEFT)
        self.date_entry = ctk.CTkEntry(row, textvariable=self.weight_date_var, width=130)
        self.date_entry.pack(side=ctk.LEFT, padx=(8, 8))

        ctk.CTkButton(
            row, text="📅", command=self._open_calendar, height=30,
            width=44, corner_radius=8,
        ).pack(side=ctk.LEFT, padx=(0, 16))

        ctk.CTkLabel(row, text="Weight (kg):", width=90, anchor="w").pack(side=ctk.LEFT)
        self.weight_entry = ctk.CTkEntry(row, textvariable=self.weight_value_var, width=120)
        self.weight_entry.pack(side=ctk.LEFT, padx=(8, 16))

        self.log_weight_btn = ctk.CTkButton(
            row, text="Log Weight", command=self.log_weight,
            height=32, width=120, corner_radius=8,
        )
        self.log_weight_btn.pack(side=ctk.LEFT, padx=(0, 8))

        # --- Status label --------------------------------------------- #
        self.weight_status_var = ctk.StringVar(value="")
        self.weight_status_label = ctk.CTkLabel(
            tab, textvariable=self.weight_status_var, font=ctk.CTkFont(size=13)
        )
        self.weight_status_label.pack(pady=(0, 10))

        # --- Weight log list ------------------------------------------ #
        list_frame = ctk.CTkFrame(tab, corner_radius=12)
        list_frame.pack(fill=ctk.X, pady=(0, 14))

        ctk.CTkLabel(
            list_frame, text="Weight History", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w", padx=18, pady=(14, 8))

        self.weight_header = ctk.CTkFrame(list_frame, fg_color="transparent")
        self.weight_header.pack(fill=ctk.X, padx=18, pady=(0, 6))
        ctk.CTkLabel(
            self.weight_header, text="Date", width=130, anchor="w",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("gray50", "gray60"),
        ).pack(side=ctk.LEFT)
        ctk.CTkLabel(
            self.weight_header, text="Weight (kg)", width=110, anchor="w",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("gray50", "gray60"),
        ).pack(side=ctk.LEFT, padx=(20, 0))
        ctk.CTkLabel(
            self.weight_header, text="Action", width=70, anchor="w",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("gray50", "gray60"),
        ).pack(side=ctk.LEFT, padx=(20, 0))

        self.weight_scrollable = ctk.CTkScrollableFrame(list_frame, corner_radius=10, height=160)
        self.weight_scrollable.pack(fill=ctk.X, padx=18, pady=(0, 14))

        # --- Graph ---------------------------------------------------- #
        graph_frame = ctk.CTkFrame(tab, corner_radius=12)
        graph_frame.pack(fill=ctk.BOTH, expand=True)

        ctk.CTkLabel(
            graph_frame, text="Weight Over Time", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w", padx=18, pady=(14, 8))

        self.graph_frame = ctk.CTkFrame(graph_frame, corner_radius=10)
        self.graph_frame.pack(fill=ctk.BOTH, expand=True, padx=18, pady=(0, 14))
        self._draw_empty_graph()

    # ------------------------------------------------------------------ #
    # Food Search tab
    # ------------------------------------------------------------------ #
    def _build_food_tab(self) -> None:
        """Build the Open Food Facts product search tab."""
        tab = self.tab_food

        # --- Search frame --------------------------------------------- #
        search_frame = ctk.CTkFrame(tab, corner_radius=12)
        search_frame.pack(fill=ctk.X, pady=(0, 14))

        ctk.CTkLabel(
            search_frame, text="Food Search", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w", padx=18, pady=(14, 10))

        mode_row = ctk.CTkFrame(search_frame, fg_color="transparent")
        mode_row.pack(fill=ctk.X, padx=18, pady=(0, 10))

        self.food_mode_var = ctk.StringVar(value="barcode")
        ctk.CTkRadioButton(
            mode_row, text="By barcode", variable=self.food_mode_var, value="barcode",
        ).pack(side=ctk.LEFT, padx=(0, 20))
        ctk.CTkRadioButton(
            mode_row, text="By name", variable=self.food_mode_var, value="name",
        ).pack(side=ctk.LEFT)

        query_row = ctk.CTkFrame(search_frame, fg_color="transparent")
        query_row.pack(fill=ctk.X, padx=18, pady=(0, 14))

        self.food_query_var = ctk.StringVar()
        ctk.CTkLabel(
            query_row, text="Barcode / product name:", width=170, anchor="w"
        ).pack(side=ctk.LEFT)
        self.food_entry = ctk.CTkEntry(query_row, textvariable=self.food_query_var, width=260)
        self.food_entry.pack(side=ctk.LEFT, padx=(8, 8))

        ctk.CTkButton(
            query_row, text="Search", command=self.search_food,
            height=32, width=100, corner_radius=8,
        ).pack(side=ctk.LEFT)

        self.food_entry.bind("<Return>", lambda _event: self.search_food())

        # --- Status label -------------------------------------------- #
        self.food_status_var = ctk.StringVar(value="")
        self.food_status_label = ctk.CTkLabel(
            tab, textvariable=self.food_status_var, font=ctk.CTkFont(size=13)
        )
        self.food_status_label.pack(pady=(0, 10))

        # --- Results ------------------------------------------------- #
        results_frame = ctk.CTkFrame(tab, corner_radius=12)
        results_frame.pack(fill=ctk.BOTH, expand=True)

        ctk.CTkLabel(
            results_frame, text="Results", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w", padx=18, pady=(14, 8))

        self.food_results_scrollable = ctk.CTkScrollableFrame(
            results_frame, corner_radius=10, height=300
        )
        self.food_results_scrollable.pack(fill=ctk.BOTH, expand=True, padx=18, pady=(0, 14))
        self._set_food_placeholder("Enter a barcode or product name and press Search.")

    # ------------------------------------------------------------------ #
    # Food Search actions
    # ------------------------------------------------------------------ #
    def search_food(self) -> None:
        """Look up a product on Open Food Facts in a background thread.

        Network lookups never run on the Tkinter main thread, so the UI
        stays responsive on slow or offline connections.
        """
        query = self.food_query_var.get().strip()
        if not query:
            messagebox.showwarning("Empty input", "Please enter a barcode or product name.")
            return

        self.food_status_var.set("Searching Open Food Facts...")
        self.food_status_label.configure(text_color=("gray50", "gray60"))
        self._clear_food_results()

        mode = self.food_mode_var.get()
        thread = threading.Thread(target=self._search_in_background, args=(mode, query), daemon=True)
        thread.start()

    def _search_in_background(self, mode: str, query: str) -> None:
        """Run the Open Food Facts lookup off the main thread.

        All UI updates are scheduled back on the main thread via
        ``root.after(0, ...)``.
        """
        try:
            if mode == "barcode":
                product = self.food_service.search_by_barcode(query)
                products = [product] if product is not None else []
                if not products:
                    self.root.after(0, lambda: self._set_food_not_found(f"No product found for barcode '{query}'."))
                    return
            else:
                products = self.food_service.search_by_name(query)
                if not products:
                    self.root.after(0, lambda: self._set_food_not_found(f"No products found for '{query}'."))
                    return
        except Exception:  # noqa: BLE001 - service should not raise; fail gracefully
            self.root.after(0, lambda: self._set_food_not_found("Search failed. Please try again."))
            return
        self.root.after(0, lambda: self._display_food_results(products))
        self.root.after(0, lambda: self.food_status_var.set(f"Found {len(products)} product(s)."))
        self.root.after(
            0, lambda: self.food_status_label.configure(text_color=("#2E8B57", "#4CAF50"))
        )

    def _set_food_not_found(self, message: str) -> None:
        """Show a not-found or error message in the status label."""
        self.food_status_var.set(message)
        self.food_status_label.configure(text_color=("#EF4444", "#F87171"))

    def _clear_food_results(self) -> None:
        """Remove all result rows from the results panel."""
        for widget in self.food_results_scrollable.winfo_children():
            widget.destroy()

    def _set_food_placeholder(self, text: str) -> None:
        """Show the empty-state placeholder in the results panel."""
        self._clear_food_results()
        placeholder = ctk.CTkLabel(
            self.food_results_scrollable,
            text=text,
            text_color=("gray60", "gray50"),
        )
        placeholder.pack(pady=40)

    def _display_food_results(self, products: list[FoodProduct]) -> None:
        """Render a list of products in the results panel."""
        self._clear_food_results()
        for product in products:
            self._add_food_result_row(product)

    def _add_food_result_row(self, product: FoodProduct) -> None:
        """Add a single product result card to the results panel."""
        row = ctk.CTkFrame(self.food_results_scrollable, corner_radius=10)
        row.pack(fill=ctk.X, pady=4, padx=4)

        ctk.CTkLabel(
            row, text=product.name or "(unnamed product)",
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
        ).pack(anchor="w", padx=12, pady=(8, 2))

        details = (
            f"Brand: {product.brand or '—'}    "
            f"Barcode: {product.code or '—'}    "
            f"Serving size: {product.serving_size or '—'}"
        )
        ctk.CTkLabel(row, text=details, anchor="w", font=ctk.CTkFont(size=12)).pack(
            anchor="w", padx=12, pady=(0, 2)
        )

        nutrition = (
            f"Per 100g — "
            f"Calories: {product.calories_per_100g:.1f} kcal   "
            f"Protein: {product.protein_per_100g:.1f} g   "
            f"Carbs: {product.carbs_per_100g:.1f} g   "
            f"Fat: {product.fat_per_100g:.1f} g"
        )
        ctk.CTkLabel(
            row, text=nutrition, anchor="w",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#3B82F6", "#60A5FA"),
        ).pack(anchor="w", padx=12, pady=(2, 8))

    # ------------------------------------------------------------------ #
    # Profiles actions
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
        self._refresh_profile_selector()

    def refresh_profiles(self) -> None:
        """Reload the profiles list from the database."""
        for widget in self.scrollable.winfo_children():
            widget.destroy()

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
            command=lambda pid=profile.id, pname=profile.name: self.delete_selected(pid, pname),
        ).pack(side=ctk.LEFT, padx=(12, 0))

    def delete_selected(self, profile_id: int, name: str) -> None:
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
            self._refresh_profile_selector()
            self._refresh_weight_logs()
            self._refresh_weight_graph()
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

    def _filter_numeric(self, var: ctk.StringVar, numeric_type: str) -> None:
        """Strip non-numeric characters from a StringVar.

        "decimal" fields (weight, height) allow digits and one decimal point.
        "int" fields (age) allow digits only.
        """
        value = var.get()
        if numeric_type == "decimal":
            filtered = ""
            dot_seen = False
            for ch in value:
                if ch.isdigit():
                    filtered += ch
                elif ch == "." and not dot_seen:
                    filtered += ch
                    dot_seen = True
        else:  # "int"
            filtered = "".join(ch for ch in value if ch.isdigit())
        if filtered != value:
            var.set(filtered)

    # ------------------------------------------------------------------ #
    # Weight log actions
    # ------------------------------------------------------------------ #
    def _refresh_profile_selector(self) -> None:
        """Repopulate the profile dropdown on the weight tab.

        Preserves the currently selected profile if it still exists.
        """
        current = self.profile_selector.get()
        profiles = get_all_profiles()
        self.profile_name_to_id = {p.name: p.id for p in profiles}
        values = list(self.profile_name_to_id.keys()) or ["No profiles"]
        self.profile_selector.configure(values=values)
        if current in self.profile_name_to_id:
            self.profile_selector.set(current)
        else:
            self.profile_selector.set(values[0])
        has_profiles = bool(profiles)
        self.log_weight_btn.configure(state="normal" if has_profiles else "disabled")

    def _on_profile_selected(self, _choice: str) -> None:
        """Callback when the user picks a profile in the weight tab."""
        self._refresh_weight_logs()
        self._refresh_weight_graph()

    def _get_selected_profile_id(self) -> int | None:
        name = self.profile_selector.get()
        if name == "No profiles" or name not in self.profile_name_to_id:
            return None
        return self.profile_name_to_id[name]

    def _open_calendar(self) -> None:
        """Open a popup calendar to pick a date (DD-MM-YYYY)."""
        cal = ctk.CTkToplevel(self.root)
        cal.title("Select Date")
        cal.geometry("300x340")
        cal.resizable(False, False)
        cal.grab_set()  # modal

        # Parse the currently displayed date to pre-select.
        try:
            current_date = datetime.strptime(self.weight_date_var.get().strip(), "%d-%m-%Y").date()
        except ValueError:
            current_date = date.today()

        cal_year = [current_date.year]
        cal_month = [current_date.month]

        header = ctk.CTkFrame(cal, fg_color="transparent")
        header.pack(fill=ctk.X, pady=(12, 6))

        def prev_month() -> None:
            cal_month[0] -= 1
            if cal_month[0] < 1:
                cal_month[0] = 12
                cal_year[0] -= 1
            _render()

        def next_month() -> None:
            cal_month[0] += 1
            if cal_month[0] > 12:
                cal_month[0] = 1
                cal_year[0] += 1
            _render()

        ctk.CTkButton(header, text="<", width=32, command=prev_month).pack(side=ctk.LEFT, padx=(16, 4))
        month_label = ctk.CTkLabel(header, text="", font=ctk.CTkFont(size=15, weight="bold"))
        month_label.pack(side=ctk.LEFT, expand=True)
        ctk.CTkButton(header, text=">", width=32, command=next_month).pack(side=ctk.RIGHT, padx=(4, 16))

        weekday_names = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
        weekday_frame = ctk.CTkFrame(cal, fg_color="transparent")
        weekday_frame.pack(pady=(0, 4))
        for wd in weekday_names:
            ctk.CTkLabel(weekday_frame, text=wd, width=32,
                         font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=("gray50", "gray60")).pack(side=ctk.LEFT, padx=2)

        days_frame = ctk.CTkFrame(cal, fg_color="transparent")
        days_frame.pack(pady=(0, 10))

        selected_day = {"value": None}  # stores a date object

        def _render() -> None:
            for widget in days_frame.winfo_children():
                widget.destroy()
            month_name = date(cal_year[0], cal_month[0], 1).strftime("%B %Y")
            month_label.configure(text=month_name)

            first = date(cal_year[0], cal_month[0], 1)
            # Monday = 0 ... Sunday = 6
            start_offset = first.weekday()
            import calendar as _cal
            month_days = _cal.monthrange(cal_year[0], cal_month[0])[1]

            for i in range(start_offset + month_days):
                row = i // 7
                col = i % 7
                if i < start_offset:
                    ctk.CTkLabel(days_frame, text="", width=32).grid(row=row, column=col, padx=2, pady=2)
                else:
                    day = i - start_offset + 1
                    is_today = day == date.today().day and cal_month[0] == date.today().month and cal_year[0] == date.today().year
                    sel = selected_day["value"]
                    is_selected = sel is not None and sel.year == cal_year[0] and sel.month == cal_month[0] and sel.day == day

                    def make_cmd(d=day):
                        return lambda: _pick_day(d)

                    ctk.CTkButton(
                        days_frame, text=str(day), width=32, height=32, corner_radius=16,
                        command=make_cmd(),
                        fg_color="#3B82F6" if is_selected else ("#BFDBFE" if is_today else ("#E5E7EB", "#374151")),
                        text_color="#1E40AF" if (is_today and not is_selected) else ("white" if is_selected else ("gray10", "white")),
                    ).grid(row=row, column=col, padx=2, pady=2)

        def _pick_day(day: int) -> None:
            selected_day["value"] = date(cal_year[0], cal_month[0], day)
            _render()

        def _confirm() -> None:
            chosen = selected_day["value"] if selected_day["value"] is not None else current_date
            self.weight_date_var.set(chosen.strftime("%d-%m-%Y"))
            cal.destroy()

        btn_frame = ctk.CTkFrame(cal, fg_color="transparent")
        btn_frame.pack(pady=(0, 14))

        def _pick_today() -> None:
            cal_year[0] = date.today().year
            cal_month[0] = date.today().month
            selected_day["value"] = date.today()
            _render()

        ctk.CTkButton(btn_frame, text="Cancel", width=80, command=cal.destroy,
                      fg_color=("gray75", "gray25"), hover_color=("gray65", "gray35"),
                      text_color=("gray10", "white")).pack(side=ctk.LEFT, padx=(0, 10))
        ctk.CTkButton(btn_frame, text="Today", width=80, command=_pick_today).pack(side=ctk.LEFT, padx=(0, 10))
        ctk.CTkButton(btn_frame, text="OK", width=80, command=_confirm).pack(side=ctk.LEFT)

        _render()
        cal.wait_window()

    def log_weight(self) -> None:
        """Validate and save a daily weight entry."""
        profile_id = self._get_selected_profile_id()
        if profile_id is None:
            messagebox.showwarning("No profile", "Please create a profile first, then select it.")
            return

        date_str = self.weight_date_var.get().strip()
        try:
            weight = float(self.weight_value_var.get())
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter a valid weight.")
            return

        # Convert DD-MM-YYYY (display) -> YYYY-MM-DD (storage).
        try:
            storage_date = datetime.strptime(date_str, "%d-%m-%Y").strftime("%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid input", "Date must be in DD-MM-YYYY format.")
            return

        try:
            log_daily_weight(profile_id, weight, storage_date)
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc))
            return

        self.weight_value_var.set("")
        self.weight_status_var.set(f"Logged {weight} kg on {date_str}")
        self.weight_status_label.configure(text_color=("#2E8B57", "#4CAF50"))
        self._refresh_weight_logs()
        self._refresh_weight_graph()

    def _refresh_weight_logs(self) -> None:
        """Reload the weight history list for the selected profile."""
        for widget in self.weight_scrollable.winfo_children():
            widget.destroy()

        profile_id = self._get_selected_profile_id()
        if profile_id is None:
            empty = ctk.CTkLabel(
                self.weight_scrollable,
                text="Select a profile to view its weight history.",
                text_color=("gray60", "gray50"),
            )
            empty.pack(pady=24)
            return

        logs = get_profile_weight_history(profile_id)
        if not logs:
            empty = ctk.CTkLabel(
                self.weight_scrollable,
                text="No weight entries yet for this profile.",
                text_color=("gray60", "gray50"),
            )
            empty.pack(pady=24)
            return

        # Rows (newest first)
        for log in reversed(logs):
            row = ctk.CTkFrame(self.weight_scrollable, corner_radius=8)
            row.pack(fill=ctk.X, pady=2)
            ctk.CTkLabel(row, text=log.date, width=130, anchor="w",
                         font=ctk.CTkFont(size=12)).pack(side=ctk.LEFT)
            ctk.CTkLabel(row, text=f"{log.weight:.1f} kg", width=110, anchor="w",
                         font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=("#3B82F6", "#60A5FA")).pack(side=ctk.LEFT, padx=(20, 0))
            ctk.CTkButton(
                row, text="Delete", width=70, height=26,
                fg_color="#EF4444", hover_color="#DC2626",
                command=lambda lid=log.id: self.delete_weight_log(lid),
            ).pack(side=ctk.LEFT, padx=(20, 0))

    def delete_weight_log(self, log_id: int) -> None:
        """Delete a single weight log entry."""
        if remove_weight_log(log_id):
            self.weight_status_var.set("Weight entry deleted.")
            self.weight_status_label.configure(text_color=("#EF4444", "#F87171"))
            self._refresh_weight_logs()
            self._refresh_weight_graph()
        else:
            messagebox.showerror("Error", "Weight entry could not be deleted.")

    # ------------------------------------------------------------------ #
    # Graphing
    # ------------------------------------------------------------------ #
    def _draw_empty_graph(self) -> None:
        for widget in self.graph_frame.winfo_children():
            widget.destroy()
        ctk.CTkLabel(
            self.graph_frame,
            text="Select a profile to view its weight graph.",
            text_color=("gray60", "gray50"),
        ).pack(expand=True)

    def _refresh_weight_graph(self) -> None:
        """Draw the weight-over-time line chart for the selected profile."""
        for widget in self.graph_frame.winfo_children():
            widget.destroy()

        profile_id = self._get_selected_profile_id()
        if profile_id is None:
            self._draw_empty_graph()
            return

        logs = get_profile_weight_history(profile_id)
        if not logs:
            ctk.CTkLabel(
                self.graph_frame,
                text="No weight data yet for this profile.",
                text_color=("gray60", "gray50"),
            ).pack(expand=True)
            return

        dates = [datetime.strptime(log.date, "%Y-%m-%d").date() for log in logs]
        weights = [log.weight for log in logs]

        try:
            # Force Tkinter to compute the frame's actual size before sizing
            # the matplotlib figure, so the chart fills the available space.
            self.root.update_idletasks()
            frame_w = self.graph_frame.winfo_width()
            frame_h = self.graph_frame.winfo_height()
            dpi = 100
            if frame_w > 1 and frame_h > 1:
                figsize = (frame_w / dpi, frame_h / dpi)
            else:
                figsize = (7, 3.2)

            fig = Figure(figsize=figsize, dpi=dpi, tight_layout=True)
            ax = fig.add_subplot(111)
            ax.plot(dates, weights, marker="o", color="#3B82F6", linewidth=2, markersize=5)
            ax.set_ylabel("Weight (kg)", fontsize=11)
            ax.grid(True, alpha=0.3)
            ax.tick_params(axis="both", labelsize=9)

            # Set x-axis limits with padding so a single data point shows its
            # real date instead of a default boundary like Jan 01.
            from datetime import timedelta

            date_min = min(dates)
            date_max = max(dates)
            if len(dates) == 1:
                padding = timedelta(days=1)
            else:
                padding = (date_max - date_min) * 0.1
                if padding.total_seconds() <= 0:
                    padding = timedelta(days=1)
            ax.set_xlim(date_min - padding, date_max + padding)

            # Force ticks at each logged date so labels always match the data.
            ax.set_xticks(dates)

            # Format x-axis as dates.
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
            fig.autofmt_xdate()

            # Annotate the latest weight.
            latest = get_most_recent_weight(profile_id)
            if latest is not None:
                ax.annotate(
                    f"{latest.weight:.1f} kg",
                    xy=(dates[-1], weights[-1]),
                    xytext=(5, 5),
                    textcoords="offset points",
                    fontsize=9,
                    color="#3B82F6",
                    fontweight="bold",
                )

            self.weight_fig = fig
            canvas = FigureCanvasTkAgg(fig, master=self.graph_frame)
            canvas.draw()
            canvas_widget = canvas.get_tk_widget()
            canvas_widget.pack(fill=ctk.BOTH, expand=True)
            self.weight_canvas = canvas

            # Ensure the canvas widget gets its final dimensions.
            self.root.update_idletasks()
        except Exception as exc:  # noqa: BLE001
            ctk.CTkLabel(
                self.graph_frame,
                text=f"Unable to render chart: {exc}",
                text_color=("#EF4444", "#F87171"),
            ).pack(expand=True)
