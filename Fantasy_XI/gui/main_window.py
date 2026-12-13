"""Main application window for Fantasy XI."""

from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, List, Optional, Union

from database.db_connection import initialize_database
from gui.evaluate_team import EvaluateTeamWindow
from gui.leaderboard import LeaderboardWindow
from gui.manage_teams import NewTeamDialog, OpenTeamDialog, PlayerDetailsDialog
from gui.team_selection import TeamSelectionPanel
from gui.theme import COLORS, FONTS, configure_styles
from models.player import Player
from services.player_service import get_players_by_category, get_players_by_ids
from services.team_service import (
    MAX_BUDGET,
    REQUIRED_TEAM_SIZE,
    calculate_total_value,
    count_categories,
    save_team,
    validate_add_player,
)


class FantasyXIApp:
    """Main desktop GUI controller for Fantasy XI."""

    def __init__(
        self,
        root: tk.Tk,
        db_path: Optional[Union[str, Path]] = None,
    ) -> None:
        self.root = root
        self.db_path = initialize_database(db_path)

        self.root.title("Fantasy XI – Fantasy Cricket Team Manager")
        self.root.geometry("1080x700")
        self.root.minsize(940, 620)
        self.root.configure(bg=COLORS["bg"])

        configure_styles(self.root)

        # Active team state
        self.team_active: bool = False
        self.current_team_id: Optional[int] = None
        self.current_team_name: Optional[str] = None
        self.selected_players: List[Player] = []
        self.is_dirty: bool = False

        self.category_labels: Dict[str, ttk.Label] = {}
        self.total_count_label: Optional[ttk.Label] = None
        self.points_avail_label: Optional[ttk.Label] = None
        self.points_used_label: Optional[ttk.Label] = None
        self.budget_bar: Optional[ttk.Progressbar] = None
        self.status_var = tk.StringVar(
            value="Ready. Use Manage Teams -> New Team or Open Team to begin."
        )

        self._build_menu()
        self._build_layout()
        self._bind_shortcuts()
        self._refresh_ui()

        self.root.protocol("WM_DELETE_WINDOW", self._on_exit)

    def _build_menu(self) -> None:
        menubar = tk.Menu(self.root)

        manage_menu = tk.Menu(menubar, tearoff=0)
        manage_menu.add_command(
            label="New Team", accelerator="Ctrl+N", command=self.new_team
        )
        manage_menu.add_command(
            label="Open Team", accelerator="Ctrl+O", command=self.open_team
        )
        manage_menu.add_command(
            label="Save Team", accelerator="Ctrl+S", command=self.save_current_team
        )
        manage_menu.add_command(
            label="Evaluate Team", accelerator="Ctrl+E", command=self.evaluate_team
        )
        manage_menu.add_separator()
        manage_menu.add_command(
            label="Leaderboard", accelerator="Ctrl+L", command=self.open_leaderboard
        )
        manage_menu.add_separator()
        manage_menu.add_command(label="Exit", command=self._on_exit)

        menubar.add_cascade(label="Manage Teams", menu=manage_menu)
        self.root.config(menu=menubar)

    def _build_layout(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)

        # Header Banner
        header = tk.Frame(self.root, bg=COLORS["navy"], padx=18, pady=12)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        title_box = tk.Frame(header, bg=COLORS["navy"])
        title_box.grid(row=0, column=0, sticky="w")
        tk.Label(
            title_box,
            text="Fantasy XI",
            bg=COLORS["navy"],
            fg="#FFFFFF",
            font=FONTS["title"],
        ).pack(anchor=tk.W)
        tk.Label(
            title_box,
            text="Python-Based Fantasy Cricket Team Management and Scoring System",
            bg=COLORS["navy"],
            fg="#CBD5E1",
            font=FONTS["subtitle"],
        ).pack(anchor=tk.W)

        quick_actions = tk.Frame(header, bg=COLORS["navy"])
        quick_actions.grid(row=0, column=1, sticky="e")
        for text, cmd in (
            ("New Team", self.new_team),
            ("Open Team", self.open_team),
            ("Save Team", self.save_current_team),
            ("Evaluate Team", self.evaluate_team),
            ("Leaderboard", self.open_leaderboard),
        ):
            ttk.Button(
                quick_actions,
                text=text,
                style="Header.TButton",
                command=cmd,
            ).pack(side=tk.LEFT, padx=(6, 0))

        # Top Info Row: Your Selections + Points Information
        top_row = ttk.Frame(self.root, style="Main.TFrame", padding=(16, 12, 16, 8))
        top_row.grid(row=1, column=0, sticky="ew")
        top_row.columnconfigure(0, weight=3)
        top_row.columnconfigure(1, weight=2)

        # Your Selections Card
        selections_card = ttk.Frame(top_row, style="Card.TFrame", padding=14)
        selections_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        sel_title_row = ttk.Frame(selections_card, style="Card.TFrame")
        sel_title_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(
            sel_title_row, text="Your Selections", style="CardTitle.TLabel"
        ).pack(side=tk.LEFT)
        self.total_count_label = ttk.Label(
            sel_title_row,
            text="Total Players: 0 / 11",
            style="Muted.TLabel",
        )
        self.total_count_label.pack(side=tk.RIGHT)

        badges_row = ttk.Frame(selections_card, style="Card.TFrame")
        badges_row.pack(fill=tk.X)

        categories = [
            ("BAT", "Batsmen (BAT): 0"),
            ("BOW", "Bowlers (BOW): 0"),
            ("AR", "All-rounders (AR): 0"),
            ("WK", "Wicket-keeper (WK): 0"),
        ]
        for idx, (cat_key, default_text) in enumerate(categories):
            lbl = ttk.Label(
                badges_row,
                text=default_text,
                style="StatBadge.TLabel",
            )
            lbl.grid(row=0, column=idx, padx=(0, 8), sticky="w")
            self.category_labels[cat_key] = lbl

        # Points Information Card
        points_card = ttk.Frame(top_row, style="Card.TFrame", padding=14)
        points_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        points_card.columnconfigure(0, weight=1)
        points_card.columnconfigure(1, weight=1)

        ttk.Label(
            points_card, text="Points Budget", style="CardTitle.TLabel"
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        self.points_avail_label = ttk.Label(
            points_card,
            text=f"Points Available: {MAX_BUDGET}",
            style="PointsGood.TLabel",
        )
        self.points_avail_label.grid(row=1, column=0, sticky="w")

        self.points_used_label = ttk.Label(
            points_card,
            text="Points Used: 0",
            style="PointsUsed.TLabel",
        )
        self.points_used_label.grid(row=1, column=1, sticky="e")

        self.budget_bar = ttk.Progressbar(
            points_card,
            style="Budget.Horizontal.TProgressbar",
            maximum=MAX_BUDGET,
            value=0,
        )
        self.budget_bar.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        # Main Player Selection Area
        selection_container = ttk.Frame(
            self.root, style="Main.TFrame", padding=(16, 4, 16, 8)
        )
        selection_container.grid(row=2, column=0, sticky="nsew")
        selection_container.columnconfigure(0, weight=1)
        selection_container.rowconfigure(0, weight=1)

        self.selection_panel = TeamSelectionPanel(
            selection_container,
            on_category_change=self._on_category_change,
            on_add_player=self._on_add_player,
            on_remove_player=self._on_remove_player,
            on_view_details=self._on_view_player_details,
            on_player_highlight=self._on_player_highlight,
        )
        self.selection_panel.grid(row=0, column=0, sticky="nsew")

        # Bottom Status Bar
        status_bar = tk.Frame(self.root, bg=COLORS["navy"], padx=14, pady=6)
        status_bar.grid(row=3, column=0, sticky="ew")
        tk.Label(
            status_bar,
            textvariable=self.status_var,
            bg=COLORS["navy"],
            fg="#E2E8F0",
            font=FONTS["small"],
            anchor=tk.W,
        ).pack(fill=tk.X)

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-n>", lambda _e: self.new_team())
        self.root.bind("<Control-N>", lambda _e: self.new_team())
        self.root.bind("<Control-o>", lambda _e: self.open_team())
        self.root.bind("<Control-O>", lambda _e: self.open_team())
        self.root.bind("<Control-s>", lambda _e: self.save_current_team())
        self.root.bind("<Control-S>", lambda _e: self.save_current_team())
        self.root.bind("<Control-e>", lambda _e: self.evaluate_team())
        self.root.bind("<Control-E>", lambda _e: self.evaluate_team())
        self.root.bind("<Control-l>", lambda _e: self.open_leaderboard())
        self.root.bind("<Control-L>", lambda _e: self.open_leaderboard())

    def _confirm_discard_unsaved(self) -> bool:
        if not self.is_dirty:
            return True
        return messagebox.askyesno(
            "Unsaved Changes",
            f"Team '{self.current_team_name}' has unsaved changes.\n"
            "Do you want to discard them and continue?",
            parent=self.root,
        )

    def _refresh_ui(self) -> None:
        counts = count_categories(self.selected_players)
        self.category_labels["BAT"].configure(
            text=f"Batsmen (BAT): {counts['BAT']}"
        )
        self.category_labels["BOW"].configure(
            text=f"Bowlers (BOW): {counts['BOW']}"
        )
        self.category_labels["AR"].configure(
            text=f"All-rounders (AR): {counts['AR']}"
        )
        self.category_labels["WK"].configure(
            text=f"Wicket-keeper (WK): {counts['WK']}"
        )
        if self.total_count_label:
            self.total_count_label.configure(
                text=f"Total Players: {len(self.selected_players)} / {REQUIRED_TEAM_SIZE}"
            )

        points_used = calculate_total_value(self.selected_players)
        points_avail = MAX_BUDGET - points_used
        if self.points_avail_label:
            self.points_avail_label.configure(
                text=f"Points Available: {points_avail}"
            )
        if self.points_used_label:
            self.points_used_label.configure(text=f"Points Used: {points_used}")
        if self.budget_bar:
            self.budget_bar["value"] = min(points_used, MAX_BUDGET)

        current_cat = self.selection_panel.get_current_category()
        available_players = get_players_by_category(
            current_cat, db_path=self.db_path
        )
        self.selection_panel.refresh(
            available_players=available_players,
            selected_players=self.selected_players,
            team_name=self.current_team_name,
            team_active=self.team_active,
        )

    def _on_category_change(self, _category: str) -> None:
        self._refresh_ui()

    def _on_add_player(self, player: Player) -> None:
        if not self.team_active:
            return
        ok, message = validate_add_player(self.selected_players, player)
        if not ok:
            messagebox.showwarning("Selection Rule", message, parent=self.root)
            self.status_var.set(message)
            return

        self.selected_players.append(player)
        self.is_dirty = True
        self._refresh_ui()
        self.status_var.set(
            f"Added {player.player} ({player.ui_category}, {player.value} pts) "
            f"to '{self.current_team_name}'."
        )

    def _on_remove_player(self, player: Player) -> None:
        if not self.team_active:
            return
        self.selected_players = [
            p for p in self.selected_players if p.id != player.id
        ]
        self.is_dirty = True
        self._refresh_ui()
        self.status_var.set(
            f"Removed {player.player} from '{self.current_team_name}'."
        )

    def _on_view_player_details(self, player: Player) -> None:
        dialog = PlayerDetailsDialog(self.root, player, db_path=self.db_path)
        self.root.wait_window(dialog)

    def _on_player_highlight(self, player: Optional[Player]) -> None:
        if player is None:
            return
        self.status_var.set(
            f"{player.player} | Category: {player.ctg} | Value: {player.value} pts | "
            f"Matches: {player.matches} | Career Runs: {player.runs} | "
            f"100s: {player.hundreds} | 50s: {player.fifties}"
        )

    def new_team(self) -> None:
        if not self._confirm_discard_unsaved():
            return

        dialog = NewTeamDialog(self.root, db_path=self.db_path)
        self.root.wait_window(dialog)
        if not dialog.result:
            return

        self.team_active = True
        self.current_team_id = None
        self.current_team_name = dialog.result
        self.selected_players = []
        self.is_dirty = True
        self._refresh_ui()
        self.status_var.set(
            f"Created new team '{self.current_team_name}'. "
            "Select 4 BAT, 3 BOW, 3 AR, and 1 WK within 1000 points."
        )

    def open_team(self) -> None:
        if not self._confirm_discard_unsaved():
            return

        dialog = OpenTeamDialog(self.root, db_path=self.db_path)
        self.root.wait_window(dialog)
        if not dialog.result:
            return

        team = dialog.result
        self.team_active = True
        self.current_team_id = team.id
        self.current_team_name = team.name
        self.selected_players = get_players_by_ids(
            team.player_ids, db_path=self.db_path
        )
        self.is_dirty = False
        self._refresh_ui()
        self.status_var.set(
            f"Opened team '{team.name}' ({len(self.selected_players)} players, "
            f"{team.value} pts)."
        )

    def save_current_team(self) -> None:
        if not self.team_active or not self.current_team_name:
            messagebox.showwarning(
                "No Active Team",
                "Create a New Team or Open an existing team before saving.",
                parent=self.root,
            )
            return

        try:
            saved_team, message = save_team(
                name=self.current_team_name,
                player_ids=[p.id for p in self.selected_players],
                team_id=self.current_team_id,
                allow_overwrite=False,
                db_path=self.db_path,
            )
        except ValueError as exc:
            messagebox.showwarning("Cannot Save Team", str(exc), parent=self.root)
            self.status_var.set(str(exc))
            return

        self.current_team_id = saved_team.id
        self.current_team_name = saved_team.name
        self.is_dirty = False
        self._refresh_ui()
        messagebox.showinfo("Team Saved", message, parent=self.root)
        self.status_var.set(message)

    def evaluate_team(self) -> None:
        win = EvaluateTeamWindow(
            self.root,
            db_path=self.db_path,
            initial_team_name=self.current_team_name if self.current_team_id else None,
            on_evaluated=lambda: self.status_var.set(
                "Team evaluation completed and saved to database."
            ),
        )
        self.root.wait_window(win)

    def open_leaderboard(self) -> None:
        win = LeaderboardWindow(self.root, db_path=self.db_path)
        self.root.wait_window(win)

    def _on_exit(self) -> None:
        if not self._confirm_discard_unsaved():
            return
        self.root.destroy()
