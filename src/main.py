"""Entry point for the Calorie Compass profile GUI."""

import tkinter as tk
from .gui import ProfileApp


def main() -> None:
    root = tk.Tk()
    ProfileApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()