"""Leaderboard popup window for Fantasy XI."""

from pathlib import Path
import tkinter as tk
from tkinter import ttk
from typing import Any, Dict, List, Optional, Union

from gui.theme import COLORS, FONTS
from services.leaderboard_service import get_leaderboard


class LeaderboardWindow(tk.Toplevel):
    """Displays ranked evaluated teams and a score comparison bar chart."""

    def __init__(
        self,
        parent: tk.Misc,
        db_path: Optional[Union[str, Path]] = None,
    ) -> None:
        super().__init__(parent)
        self.db_path = db_path

        self.title("Fantasy XI – Leaderboard")
        self.configure(bg=COLORS["bg"])
        self.minsize(680, 480)
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self.refresh()
        self._center_on_parent(parent, 740, 520)

    def _center_on_parent(
        self, parent: tk.Misc, width: int, height: int
    ) -> None:
        self.update_idletasks()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self) -> None:
        outer = ttk.Frame(self, style="Main.TFrame", padding=16)
        outer.pack(fill=tk.BOTH, expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(1, weight=1)

        header = ttk.Frame(outer, style="Card.TFrame", padding=14)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(
            header, text="Fantasy XI – Team Leaderboard", style="CardTitle.TLabel"
        ).pack(anchor=tk.W)
        ttk.Label(
            header,
            text="Rankings based on saved team evaluation results.",
            style="Muted.TLabel",
        ).pack(anchor=tk.W, pady=(2, 0))

        table_card = ttk.Frame(outer, style="Card.TFrame", padding=14)
        table_card.grid(row=1, column=0, sticky="nsew")
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        cols = ("rank", "team", "match", "value", "score")
        self.tree = ttk.Treeview(
            table_card, columns=cols, show="headings", selectmode="browse"
        )
        self.tree.heading("rank", text="Rank")
        self.tree.heading("team", text="Team Name")
        self.tree.heading("match", text="Match")
        self.tree.heading("value", text="Team Value")
        self.tree.heading("score", text="Total Fantasy Points")

        self.tree.column("rank", width=70, anchor=tk.CENTER)
        self.tree.column("team", width=210, anchor=tk.W)
        self.tree.column("match", width=110, anchor=tk.CENTER)
        self.tree.column("value", width=100, anchor=tk.CENTER)
        self.tree.column("score", width=140, anchor=tk.CENTER)

        self.tree.tag_configure("rank1", background=COLORS["gold_soft"])
        self.tree.tag_configure("rank2", background=COLORS["silver_soft"])
        self.tree.tag_configure("rank3", background=COLORS["bronze_soft"])

        yscroll = ttk.Scrollbar(
            table_card, orient=tk.VERTICAL, command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")

        # Bar chart canvas
        chart_card = ttk.Frame(outer, style="Card.TFrame", padding=12)
        chart_card.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        ttk.Label(
            chart_card, text="Score Comparison", style="CardTitle.TLabel"
        ).pack(anchor=tk.W, pady=(0, 6))

        self.chart_canvas = tk.Canvas(
            chart_card,
            height=135,
            bg=COLORS["card"],
            highlightthickness=0,
        )
        self.chart_canvas.pack(fill=tk.X, expand=True)
        self.chart_canvas.bind("<Configure>", lambda _e: self._draw_chart())

        self._rows: List[Dict[str, Any]] = []

        btn_bar = ttk.Frame(outer, style="Main.TFrame", padding=(0, 12, 0, 0))
        btn_bar.grid(row=3, column=0, sticky="ew")
        ttk.Button(
            btn_bar,
            text="Close",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side=tk.RIGHT)
        ttk.Button(
            btn_bar,
            text="Refresh",
            style="Primary.TButton",
            command=self.refresh,
        ).pack(side=tk.RIGHT, padx=(0, 8))

        self.bind("<Escape>", lambda _e: self.destroy())

    def refresh(self) -> None:
        self._rows = get_leaderboard(db_path=self.db_path)
        self.tree.delete(*self.tree.get_children())

        for row in self._rows:
            rank = row["rank"]
            tag = ()
            if rank == 1:
                tag = ("rank1",)
            elif rank == 2:
                tag = ("rank2",)
            elif rank == 3:
                tag = ("rank3",)
            self.tree.insert(
                "",
                tk.END,
                values=(
                    f"#{rank}",
                    row["team_name"],
                    row["selected_match"],
                    row["value"],
                    row["total_score"],
                ),
                tags=tag,
            )
        self._draw_chart()

    def _draw_chart(self) -> None:
        self.chart_canvas.delete("all")
        width = max(self.chart_canvas.winfo_width(), 400)
        height = self.chart_canvas.winfo_height() or 135

        if not self._rows:
            self.chart_canvas.create_text(
                width // 2,
                height // 2,
                text="No evaluated teams yet. Use Manage Teams -> Evaluate Team to score a team.",
                fill=COLORS["muted"],
                font=FONTS["body"],
            )
            return

        top_rows = self._rows[:5]
        max_score = max(max(r["total_score"] for r in top_rows), 1)
        label_w = 150
        right_pad = 65
        bar_area = max(width - label_w - right_pad, 100)
        row_h = min(24, max(18, (height - 10) // len(top_rows)))

        for idx, row in enumerate(top_rows):
            y_top = 8 + idx * row_h
            y_mid = y_top + (row_h - 6) // 2
            bar_len = int((row["total_score"] / max_score) * bar_area)

            self.chart_canvas.create_text(
                8,
                y_mid,
                anchor="w",
                text=f"#{row['rank']} {row['team_name'][:16]}",
                fill=COLORS["text"],
                font=FONTS["small"],
            )
            bar_color = COLORS["green"] if idx == 0 else COLORS["navy_light"]
            self.chart_canvas.create_rectangle(
                label_w,
                y_top + 2,
                label_w + max(bar_len, 4),
                y_top + row_h - 6,
                fill=bar_color,
                outline="",
            )
            self.chart_canvas.create_text(
                label_w + max(bar_len, 4) + 8,
                y_mid,
                anchor="w",
                text=f"{row['total_score']} pts",
                fill=COLORS["navy"],
                font=FONTS["small"],
            )
