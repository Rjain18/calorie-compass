"""Entry point for the Calorie Compass profile GUI."""

import customtkinter as ctk
from .gui import ProfileApp


def main() -> None:
    ctk.set_appearance_mode("System")  # "System", "Dark", or "Light"
    ctk.set_default_color_theme("blue")
    root = ctk.CTk()
    ProfileApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
