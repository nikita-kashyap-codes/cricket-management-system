"""Shared visual theme and ttk styling for Fantasy XI."""

import tkinter as tk
from tkinter import ttk

COLORS = {
    "navy": "#0F2744",
    "navy_light": "#1B3B66",
    "green": "#1B7A43",
    "green_hover": "#145E33",
    "green_soft": "#E8F5EE",
    "bg": "#F4F6F9",
    "card": "#FFFFFF",
    "border": "#D0D7DE",
    "text": "#1F2328",
    "muted": "#57606A",
    "danger": "#B42318",
    "warning_bg": "#FEF3C7",
    "gold_soft": "#FFFBEB",
    "silver_soft": "#F3F4F6",
    "bronze_soft": "#FDF4EB",
}

FONTS = {
    "title": ("Segoe UI", 16, "bold"),
    "subtitle": ("Segoe UI", 9),
    "section": ("Segoe UI", 11, "bold"),
    "body": ("Segoe UI", 10),
    "body_bold": ("Segoe UI", 10, "bold"),
    "small": ("Segoe UI", 9),
    "stat_value": ("Segoe UI", 12, "bold"),
}


def configure_styles(root: tk.Misc) -> ttk.Style:
    """Configure consistent ttk styles for Fantasy XI."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", font=FONTS["body"], background=COLORS["bg"], foreground=COLORS["text"])
    style.configure("Card.TFrame", background=COLORS["card"], relief="flat")
    style.configure("Main.TFrame", background=COLORS["bg"])
    style.configure("Header.TFrame", background=COLORS["navy"])

    style.configure(
        "CardTitle.TLabel",
        background=COLORS["card"],
        foreground=COLORS["navy"],
        font=FONTS["section"],
    )
    style.configure(
        "CardBody.TLabel",
        background=COLORS["card"],
        foreground=COLORS["text"],
        font=FONTS["body"],
    )
    style.configure(
        "Muted.TLabel",
        background=COLORS["card"],
        foreground=COLORS["muted"],
        font=FONTS["small"],
    )
    style.configure(
        "StatBadge.TLabel",
        background=COLORS["green_soft"],
        foreground=COLORS["green_hover"],
        font=FONTS["body_bold"],
        padding=(10, 6),
    )
    style.configure(
        "PointsGood.TLabel",
        background=COLORS["card"],
        foreground=COLORS["green"],
        font=FONTS["stat_value"],
    )
    style.configure(
        "PointsUsed.TLabel",
        background=COLORS["card"],
        foreground=COLORS["navy"],
        font=FONTS["stat_value"],
    )

    style.configure(
        "Primary.TButton",
        background=COLORS["green"],
        foreground="#FFFFFF",
        font=FONTS["body_bold"],
        padding=(12, 6),
        borderwidth=0,
    )
    style.map(
        "Primary.TButton",
        background=[("active", COLORS["green_hover"]), ("disabled", "#A3B8AD")],
        foreground=[("disabled", "#EEF2F0")],
    )

    style.configure(
        "Secondary.TButton",
        background=COLORS["navy"],
        foreground="#FFFFFF",
        font=FONTS["body_bold"],
        padding=(10, 6),
        borderwidth=0,
    )
    style.map(
        "Secondary.TButton",
        background=[("active", COLORS["navy_light"]), ("disabled", "#9AA6B5")],
        foreground=[("disabled", "#EEF2F0")],
    )

    style.configure(
        "Header.TButton",
        background=COLORS["navy_light"],
        foreground="#FFFFFF",
        font=FONTS["small"],
        padding=(10, 5),
        borderwidth=0,
    )
    style.map(
        "Header.TButton",
        background=[("active", COLORS["green"])],
    )

    style.configure(
        "Category.TRadiobutton",
        background=COLORS["card"],
        foreground=COLORS["navy"],
        font=FONTS["body_bold"],
        padding=(6, 4),
    )

    style.configure(
        "Treeview",
        background=COLORS["card"],
        fieldbackground=COLORS["card"],
        foreground=COLORS["text"],
        rowheight=28,
        font=FONTS["body"],
        borderwidth=1,
    )
    style.configure(
        "Treeview.Heading",
        background=COLORS["navy"],
        foreground="#FFFFFF",
        font=FONTS["body_bold"],
        padding=(6, 6),
    )
    style.map(
        "Treeview",
        background=[("selected", COLORS["navy_light"])],
        foreground=[("selected", "#FFFFFF")],
    )
    style.map(
        "Treeview.Heading",
        background=[("active", COLORS["navy_light"])],
    )

    style.configure(
        "Budget.Horizontal.TProgressbar",
        troughcolor="#E5E9F0",
        background=COLORS["green"],
        thickness=10,
    )

    return style
