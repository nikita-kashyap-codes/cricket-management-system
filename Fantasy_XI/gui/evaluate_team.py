"""Evaluate Team popup window for Fantasy XI."""

from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable, Dict, Optional, Union

from gui.theme import COLORS, FONTS
from models.team import Team
from services.player_service import get_all_matches, get_players_by_ids
from services.team_service import evaluate_and_save_team, get_all_teams


class EvaluateTeamWindow(tk.Toplevel):
    """Popup window to evaluate a saved fantasy team against a selected match."""

    def __init__(
        self,
        parent: tk.Misc,
        db_path: Optional[Union[str, Path]] = None,
        initial_team_name: Optional[str] = None,
        on_evaluated: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(parent)
        self.db_path = db_path
        self.on_evaluated = on_evaluated

        self.title("Evaluate the Performance of Your Fantasy Team")
        self.configure(bg=COLORS["bg"])
        self.minsize(780, 520)
        self.transient(parent)
        self.grab_set()

        self._teams_by_name: Dict[str, Team] = {}
        self.team_var = tk.StringVar()
        self.match_var = tk.StringVar()

        self._build_ui()
        self._load_dropdowns(initial_team_name)
        self._center_on_parent(parent, 840, 560)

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

        # TOP SECTION: Team & Match dropdowns
        top_card = ttk.Frame(outer, style="Card.TFrame", padding=16)
        top_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        top_card.columnconfigure(1, weight=1)
        top_card.columnconfigure(3, weight=1)

        ttk.Label(
            top_card,
            text="Evaluate the Performance of Your Fantasy Team",
            style="CardTitle.TLabel",
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))

        ttk.Label(top_card, text="Select Team:", style="CardBody.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 8)
        )
        self.team_combo = ttk.Combobox(
            top_card, textvariable=self.team_var, state="readonly", width=26
        )
        self.team_combo.grid(row=1, column=1, sticky="ew", padx=(0, 20))
        self.team_combo.bind("<<ComboboxSelected>>", self._on_team_selected)

        ttk.Label(top_card, text="Select Match:", style="CardBody.TLabel").grid(
            row=1, column=2, sticky="w", padx=(0, 8)
        )
        self.match_combo = ttk.Combobox(
            top_card, textvariable=self.match_var, state="readonly", width=22
        )
        self.match_combo.grid(row=1, column=3, sticky="ew")

        # MIDDLE SECTION: Players (left) and Points (right)
        mid_frame = ttk.Frame(outer, style="Main.TFrame")
        mid_frame.grid(row=1, column=0, sticky="nsew")
        mid_frame.columnconfigure(0, weight=1)
        mid_frame.columnconfigure(1, weight=1)
        mid_frame.rowconfigure(0, weight=1)

        # Left card: Selected Players
        left_card = ttk.Frame(mid_frame, style="Card.TFrame", padding=14)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left_card.columnconfigure(0, weight=1)
        left_card.rowconfigure(1, weight=1)

        ttk.Label(left_card, text="Selected Players", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        self.players_tree = ttk.Treeview(
            left_card,
            columns=("player", "category", "value"),
            show="headings",
            selectmode="browse",
        )
        self.players_tree.heading("player", text="Player")
        self.players_tree.heading("category", text="Category")
        self.players_tree.heading("value", text="Value")
        self.players_tree.column("player", width=155, anchor=tk.W)
        self.players_tree.column("category", width=85, anchor=tk.CENTER)
        self.players_tree.column("value", width=75, anchor=tk.CENTER)

        p_scroll = ttk.Scrollbar(
            left_card, orient=tk.VERTICAL, command=self.players_tree.yview
        )
        self.players_tree.configure(yscrollcommand=p_scroll.set)
        self.players_tree.grid(row=1, column=0, sticky="nsew")
        p_scroll.grid(row=1, column=1, sticky="ns")

        # Right card: Individual Points
        right_card = ttk.Frame(mid_frame, style="Card.TFrame", padding=14)
        right_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right_card.columnconfigure(0, weight=1)
        right_card.rowconfigure(1, weight=1)

        ttk.Label(
            right_card, text="Fantasy Points Breakdown", style="CardTitle.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self.points_tree = ttk.Treeview(
            right_card,
            columns=("player", "bat", "bowl", "field", "points"),
            show="headings",
            selectmode="browse",
        )
        self.points_tree.heading("player", text="Player")
        self.points_tree.heading("bat", text="Bat")
        self.points_tree.heading("bowl", text="Bowl")
        self.points_tree.heading("field", text="Field")
        self.points_tree.heading("points", text="Points")

        self.points_tree.column("player", width=130, anchor=tk.W)
        self.points_tree.column("bat", width=55, anchor=tk.CENTER)
        self.points_tree.column("bowl", width=55, anchor=tk.CENTER)
        self.points_tree.column("field", width=55, anchor=tk.CENTER)
        self.points_tree.column("points", width=70, anchor=tk.CENTER)

        pts_scroll = ttk.Scrollbar(
            right_card, orient=tk.VERTICAL, command=self.points_tree.yview
        )
        self.points_tree.configure(yscrollcommand=pts_scroll.set)
        self.points_tree.grid(row=1, column=0, sticky="nsew")
        pts_scroll.grid(row=1, column=1, sticky="ns")

        # SUMMARY + BOTTOM SECTION
        summary_card = ttk.Frame(outer, style="Card.TFrame", padding=14)
        summary_card.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        summary_card.columnconfigure(0, weight=1)
        summary_card.columnconfigure(1, weight=1)
        summary_card.columnconfigure(2, weight=1)

        self.summary_team_lbl = tk.Label(
            summary_card,
            text="Team Name: -",
            bg=COLORS["card"],
            fg=COLORS["navy"],
            font=FONTS["body_bold"],
            anchor=tk.W,
        )
        self.summary_team_lbl.grid(row=0, column=0, sticky="w")

        self.summary_match_lbl = tk.Label(
            summary_card,
            text="Selected Match: -",
            bg=COLORS["card"],
            fg=COLORS["navy"],
            font=FONTS["body_bold"],
            anchor=tk.W,
        )
        self.summary_match_lbl.grid(row=0, column=1, sticky="w")

        self.summary_score_lbl = tk.Label(
            summary_card,
            text="Total Fantasy Points: -",
            bg=COLORS["green_soft"],
            fg=COLORS["green_hover"],
            font=FONTS["stat_value"],
            padx=12,
            pady=6,
        )
        self.summary_score_lbl.grid(row=0, column=2, sticky="e")

        bottom_bar = ttk.Frame(outer, style="Main.TFrame", padding=(0, 12, 0, 0))
        bottom_bar.grid(row=3, column=0, sticky="ew")

        ttk.Button(
            bottom_bar,
            text="Close",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side=tk.RIGHT)

        self.calc_btn = ttk.Button(
            bottom_bar,
            text="Calculate Score",
            style="Primary.TButton",
            command=self._on_calculate_score,
        )
        self.calc_btn.pack(side=tk.RIGHT, padx=(0, 10))

        self.bind("<Escape>", lambda _e: self.destroy())

    def _load_dropdowns(self, initial_team_name: Optional[str]) -> None:
        teams = get_all_teams(db_path=self.db_path)
        self._teams_by_name = {team.name: team for team in teams}
        team_names = list(self._teams_by_name.keys())
        self.team_combo["values"] = team_names

        matches = get_all_matches(db_path=self.db_path)
        self.match_combo["values"] = matches

        if matches:
            self.match_var.set(matches[0])

        if team_names:
            if initial_team_name and initial_team_name in self._teams_by_name:
                self.team_var.set(initial_team_name)
            else:
                self.team_var.set(team_names[0])
            self._populate_selected_players()
        else:
            self.calc_btn.state(["disabled"])

    def _on_team_selected(self, _event=None) -> None:
        self._populate_selected_players()

    def _populate_selected_players(self) -> None:
        self.players_tree.delete(*self.players_tree.get_children())
        self.points_tree.delete(*self.points_tree.get_children())

        team_name = self.team_var.get()
        team = self._teams_by_name.get(team_name)
        if not team:
            return

        players = get_players_by_ids(team.player_ids, db_path=self.db_path)
        for player in players:
            self.players_tree.insert(
                "",
                tk.END,
                values=(player.player, player.ui_category, player.value),
            )

        self.summary_team_lbl.configure(text=f"Team Name: {team.name}")
        self.summary_match_lbl.configure(
            text=f"Selected Match: {self.match_var.get() or '-'}"
        )
        self.summary_score_lbl.configure(text="Total Fantasy Points: -")

    def _on_calculate_score(self) -> None:
        team_name = self.team_var.get().strip()
        match_name = self.match_var.get().strip()

        if not team_name or team_name not in self._teams_by_name:
            messagebox.showwarning(
                "Select Team",
                "Please select a saved team to evaluate.",
                parent=self,
            )
            return

        if not match_name:
            messagebox.showwarning(
                "Select Match",
                "Please select a match to evaluate against.",
                parent=self,
            )
            return

        team = self._teams_by_name[team_name]
        if team.id is None:
            return

        try:
            result = evaluate_and_save_team(
                team.id, match_name, db_path=self.db_path
            )
        except ValueError as exc:
            messagebox.showerror("Evaluation Error", str(exc), parent=self)
            return

        self.points_tree.delete(*self.points_tree.get_children())
        for item in result["players"]:
            self.points_tree.insert(
                "",
                tk.END,
                values=(
                    item["player"],
                    item["batting"],
                    item["bowling"],
                    item["fielding"],
                    item["points"],
                ),
            )

        self.summary_team_lbl.configure(
            text=f"Team Name: {result['team_name']}"
        )
        self.summary_match_lbl.configure(
            text=f"Selected Match: {result['match_name']}"
        )
        self.summary_score_lbl.configure(
            text=f"Total Fantasy Points: {result['total_score']}"
        )

        if self.on_evaluated:
            self.on_evaluated()
