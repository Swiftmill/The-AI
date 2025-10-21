"""Dark theme helpers for the tkinter application."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

BACKGROUND = "#121212"
FOREGROUND = "#f5f5f5"
ACCENT = "#4dd0e1"


def apply_dark_theme(root: tk.Tk) -> None:
    style = ttk.Style(root)
    root.configure(bg=BACKGROUND)
    style.theme_use("clam")
    style.configure("TLabel", background=BACKGROUND, foreground=FOREGROUND)
    style.configure("TButton", background="#1f1f1f", foreground=FOREGROUND)
    style.map(
        "TButton",
        background=[("active", ACCENT)],
        foreground=[("active", "black")],
    )
    style.configure("TCheckbutton", background=BACKGROUND, foreground=FOREGROUND)
    style.configure("TEntry", fieldbackground="#1f1f1f", foreground=FOREGROUND)

    text_bg = "#1e1e1e"
    for widget_class in (tk.Text, tk.Entry):
        root.option_add(f"*{widget_class.__name__}*background", text_bg)
        root.option_add(f"*{widget_class.__name__}*foreground", FOREGROUND)
        root.option_add(f"*{widget_class.__name__}*insertBackground", ACCENT)
