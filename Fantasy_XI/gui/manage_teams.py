"""Dialog windows for team creation, opening saved teams, and player details."""

from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, Optional, Union

from gui.theme import COLORS, FONTS
from models.player import CATEGORY_LABELS, Player
from models.team import Team
from services.player_service import get_player_match_performances
from services.scoring_service import calculate_player_breakdown
from services.team_service import get_all_teams, team_name_exists


def _center_modal(window: tk.Toplevel, parent: tk.Misc, width: int, height: int) -> None:
    window.update_idletasks()
    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    pw = parent.winfo_width()
    ph = parent.winfo_height()
    x = px + max(0, (pw - width) // 2)
    y = py + max(0, (ph - height) // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")


class NewTeamDialog(tk.Toplevel):
    """Modal dialog for creating a new fantasy team."""

    def __init__(
        self,
        parent: tk.Misc,
        db_path: Optional[Union[str, Path]] = None,
    ) -> None:
        super().__init__(parent)
        self.db_path = db_path
        self.result: Optional[str] = None

        self.title("Create New Team")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        card = ttk.Frame(self, style="Card.TFrame", padding=20)
        card.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)

        ttk.Label(card, text="New Fantasy Team", style="CardTitle.TLabel").pack(
            anchor=tk.W
        )
        ttk.Label(
            card,
            text="Enter a unique name for your 11-player Fantasy XI squad.",
            style="Muted.TLabel",
        ).pack(anchor=tk.W, pady=(2, 12))

        ttk.Label(card, text="Team Name:", style="CardBody.TLabel").pack(anchor=tk.W)
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(card, textvariable=self.name_var, width=36)
        self.name_entry.pack(fill=tk.X, pady=(4, 16))
        self.name_entry.focus_set()

        btn_row = ttk.Frame(card, style="Card.TFrame")
        btn_row.pack(fill=tk.X)

        ttk.Button(
            btn_row,
            text="Create Team",
            style="Primary.TButton",
            command=self._on_submit,
        ).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(
            btn_row,
            text="Cancel",
            style="Secondary.TButton",
            command=self._on_cancel,
        ).pack(side=tk.RIGHT)

        self.bind("<Return>", lambda _e: self._on_submit())
        self.bind("<Escape>", lambda _e: self._on_cancel())
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        _center_modal(self, parent, 400, 200)

    def _on_submit(self) -> None:
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning(
                "Invalid Team Name",
                "Team name cannot be empty. Please enter a valid name.",
                parent=self,
            )
            self.name_entry.focus_set()
            return

        if team_name_exists(name, db_path=self.db_path):
            messagebox.showerror(
                "Duplicate Team Name",
                f"A team named '{name}' already exists. Please choose another name.",
                parent=self,
            )
            self.name_entry.focus_set()
            return

        self.result = name
        self.destroy()

    def _on_cancel(self) -> None:
        self.result = None
        self.destroy()


class OpenTeamDialog(tk.Toplevel):
    """Modal dialog for selecting and opening a saved team from SQLite."""

    def __init__(
        self,
        parent: tk.Misc,
        db_path: Optional[Union[str, Path]] = None,
    ) -> None:
        super().__init__(parent)
        self.db_path = db_path
        self.result: Optional[Team] = None
        self._teams_by_iid: Dict[str, Team] = {}

        self.title("Open Saved Team")
        self.configure(bg=COLORS["bg"])
        self.minsize(540, 340)
        self.transient(parent)
        self.grab_set()

        container = ttk.Frame(self, style="Card.TFrame", padding=16)
        container.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        header = ttk.Frame(container, style="Card.TFrame")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        ttk.Label(header, text="Select a Saved Team", style="CardTitle.TLabel").pack(
            anchor=tk.W
        )
        ttk.Label(
            header,
            text="Choose a previously saved team to load and edit.",
            style="Muted.TLabel",
        ).pack(anchor=tk.W)

        columns = ("name", "players", "value", "match", "score")
        self.tree = ttk.Treeview(
            container, columns=columns, show="headings", selectmode="browse"
        )
        self.tree.heading("name", text="Team Name")
        self.tree.heading("players", text="Players")
        self.tree.heading("value", text="Points Used")
        self.tree.heading("match", text="Evaluated Match")
        self.tree.heading("score", text="Total Score")

        self.tree.column("name", width=180, anchor=tk.W)
        self.tree.column("players", width=70, anchor=tk.CENTER)
        self.tree.column("value", width=95, anchor=tk.CENTER)
        self.tree.column("match", width=115, anchor=tk.CENTER)
        self.tree.column("score", width=95, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(
            container, orient=tk.VERTICAL, command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")

        teams = get_all_teams(db_path=self.db_path)
        for team in teams:
            iid = str(team.id)
            self._teams_by_iid[iid] = team
            score_text = str(team.total_score) if team.total_score is not None else "-"
            match_text = team.selected_match if team.selected_match else "-"
            self.tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    team.name,
                    len(team.player_ids),
                    team.value,
                    match_text,
                    score_text,
                ),
            )

        btn_row = ttk.Frame(container, style="Card.TFrame")
        btn_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))

        self.open_btn = ttk.Button(
            btn_row,
            text="Open Team",
            style="Primary.TButton",
            command=self._on_open,
        )
        self.open_btn.pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(
            btn_row,
            text="Cancel",
            style="Secondary.TButton",
            command=self._on_cancel,
        ).pack(side=tk.RIGHT)

        if not teams:
            ttk.Label(
                btn_row,
                text="No saved teams found in database.",
                style="Muted.TLabel",
            ).pack(side=tk.LEFT)
            self.open_btn.state(["disabled"])
        else:
            first_iid = str(teams[0].id)
            self.tree.selection_set(first_iid)
            self.tree.focus(first_iid)

        self.tree.bind("<Double-Button-1>", lambda _e: self._on_open())
        self.bind("<Return>", lambda _e: self._on_open())
        self.bind("<Escape>", lambda _e: self._on_cancel())
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        _center_modal(self, parent, 620, 380)

    def _on_open(self) -> None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(
                "No Selection",
                "Please select a team from the list.",
                parent=self,
            )
            return
        self.result = self._teams_by_iid[selection[0]]
        self.destroy()

    def _on_cancel(self) -> None:
        self.result = None
        self.destroy()


class PlayerDetailsDialog(tk.Toplevel):
    """Modal dialog displaying career stats and match performance for a player."""

    def __init__(
        self,
        parent: tk.Misc,
        player: Player,
        db_path: Optional[Union[str, Path]] = None,
    ) -> None:
        super().__init__(parent)
        self.title(f"Player Details – {player.player}")
        self.configure(bg=COLORS["bg"])
        self.minsize(720, 420)
        self.transient(parent)
        self.grab_set()

        wrapper = ttk.Frame(self, style="Main.TFrame", padding=14)
        wrapper.pack(fill=tk.BOTH, expand=True)
        wrapper.columnconfigure(0, weight=1)
        wrapper.rowconfigure(1, weight=1)

        # Career summary card
        career_card = ttk.Frame(wrapper, style="Card.TFrame", padding=16)
        career_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        category_label = CATEGORY_LABELS.get(player.ui_category, player.ctg)
        ttk.Label(
            career_card,
            text=f"{player.player}  •  {category_label}",
            style="CardTitle.TLabel",
        ).pack(anchor=tk.W, pady=(0, 10))

        stats_grid = ttk.Frame(career_card, style="Card.TFrame")
        stats_grid.pack(fill=tk.X)

        stat_items = [
            ("Category", player.ctg),
            ("Player Value", f"{player.value} pts"),
            ("Total Matches", str(player.matches)),
            ("Career Runs", str(player.runs)),
            ("Centuries (100s)", str(player.hundreds)),
            ("Half-Centuries (50s)", str(player.fifties)),
        ]
        for idx, (label, val) in enumerate(stat_items):
            cell = ttk.Frame(stats_grid, style="Card.TFrame", padding=(0, 4, 16, 4))
            cell.grid(row=0, column=idx, sticky="w")
            ttk.Label(cell, text=label, style="Muted.TLabel").pack(anchor=tk.W)
            tk.Label(
                cell,
                text=val,
                bg=COLORS["card"],
                fg=COLORS["navy"],
                font=FONTS["stat_value"],
            ).pack(anchor=tk.W)

        # Match performance card
        match_card = ttk.Frame(wrapper, style="Card.TFrame", padding=16)
        match_card.grid(row=1, column=0, sticky="nsew")
        match_card.columnconfigure(0, weight=1)
        match_card.rowconfigure(1, weight=1)

        ttk.Label(
            match_card,
            text="Match Performance Records",
            style="CardTitle.TLabel",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        cols = (
            "match",
            "runs",
            "balls",
            "fours",
            "sixes",
            "bowled",
            "maiden",
            "given",
            "wkts",
            "catches",
            "stump",
            "ro",
            "pts",
        )
        tree = ttk.Treeview(match_card, columns=cols, show="headings", height=5)
        headings = {
            "match": ("Match", 80),
            "runs": ("Runs", 50),
            "balls": ("Balls", 50),
            "fours": ("4s", 40),
            "sixes": ("6s", 40),
            "bowled": ("B.Bowled", 65),
            "maiden": ("Mdn", 45),
            "given": ("Given", 52),
            "wkts": ("Wkts", 48),
            "catches": ("Catch", 52),
            "stump": ("Stump", 52),
            "ro": ("RO", 40),
            "pts": ("Fantasy Pts", 85),
        }
        for col_id, (text, width) in headings.items():
            tree.heading(col_id, text=text)
            tree.column(col_id, width=width, anchor=tk.CENTER)

        yscroll = ttk.Scrollbar(match_card, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=yscroll.set)
        tree.grid(row=1, column=0, sticky="nsew")
        yscroll.grid(row=1, column=1, sticky="ns")

        performances = get_player_match_performances(player.player, db_path=db_path)
        for perf in performances:
            pts = calculate_player_breakdown(perf)["total"]
            tree.insert(
                "",
                tk.END,
                values=(
                    perf.match_name,
                    perf.scored,
                    perf.faced,
                    perf.fours,
                    perf.sixes,
                    perf.bowled,
                    perf.maiden,
                    perf.given,
                    perf.wkts,
                    perf.catches,
                    perf.stumping,
                    perf.ro,
                    pts,
                ),
            )

        btn_frame = ttk.Frame(wrapper, style="Main.TFrame")
        btn_frame.grid(row=2, column=0, sticky="e", pady=(10, 0))
        ttk.Button(
            btn_frame,
            text="Close",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack()

        self.bind("<Escape>", lambda _e: self.destroy())
        _center_modal(self, parent, 780, 440)
