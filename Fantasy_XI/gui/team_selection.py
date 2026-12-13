"""Two-panel player selection component for Fantasy XI."""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Dict, List, Optional, Sequence

from gui.theme import COLORS, FONTS
from models.player import Player


class TeamSelectionPanel(ttk.Frame):
    """Left/right dual-list panel for browsing and selecting fantasy players."""

    CATEGORIES = ("BAT", "BOW", "AR", "WK")

    def __init__(
        self,
        parent: tk.Misc,
        on_category_change: Callable[[str], None],
        on_add_player: Callable[[Player], None],
        on_remove_player: Callable[[Player], None],
        on_view_details: Callable[[Player], None],
        on_player_highlight: Optional[Callable[[Optional[Player]], None]] = None,
    ) -> None:
        super().__init__(parent, style="Main.TFrame")
        self.on_category_change = on_category_change
        self.on_add_player = on_add_player
        self.on_remove_player = on_remove_player
        self.on_view_details = on_view_details
        self.on_player_highlight = on_player_highlight

        self._enabled = False
        self._available_by_iid: Dict[str, Player] = {}
        self._selected_by_iid: Dict[str, Player] = {}
        self._highlighted_player: Optional[Player] = None

        self.category_var = tk.StringVar(value="BAT")
        self.radio_buttons: List[ttk.Radiobutton] = []

        self._build_ui()
        self.set_enabled(False)

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=5)
        self.columnconfigure(1, weight=0)
        self.columnconfigure(2, weight=5)
        self.rowconfigure(0, weight=1)

        # LEFT PANEL: Available Players
        left_card = ttk.Frame(self, style="Card.TFrame", padding=14)
        left_card.grid(row=0, column=0, sticky="nsew")
        left_card.columnconfigure(0, weight=1)
        left_card.rowconfigure(2, weight=1)

        left_header = ttk.Frame(left_card, style="Card.TFrame")
        left_header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Label(
            left_header, text="Available Players", style="CardTitle.TLabel"
        ).pack(side=tk.LEFT)
        ttk.Label(
            left_header,
            text="Double-click or use Add →",
            style="Muted.TLabel",
        ).pack(side=tk.RIGHT)

        radio_bar = ttk.Frame(left_card, style="Card.TFrame")
        radio_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        for cat in self.CATEGORIES:
            rb = ttk.Radiobutton(
                radio_bar,
                text=cat,
                value=cat,
                variable=self.category_var,
                style="Category.TRadiobutton",
                command=self._handle_category_select,
            )
            rb.pack(side=tk.LEFT, padx=(0, 10))
            self.radio_buttons.append(rb)

        avail_cols = ("player", "value", "matches", "runs", "status")
        self.avail_tree = ttk.Treeview(
            left_card, columns=avail_cols, show="headings", selectmode="browse"
        )
        self.avail_tree.heading("player", text="Player")
        self.avail_tree.heading("value", text="Value")
        self.avail_tree.heading("matches", text="Matches")
        self.avail_tree.heading("runs", text="Runs")
        self.avail_tree.heading("status", text="Status")

        self.avail_tree.column("player", width=150, anchor=tk.W)
        self.avail_tree.column("value", width=65, anchor=tk.CENTER)
        self.avail_tree.column("matches", width=70, anchor=tk.CENTER)
        self.avail_tree.column("runs", width=75, anchor=tk.CENTER)
        self.avail_tree.column("status", width=85, anchor=tk.CENTER)

        self.avail_tree.tag_configure(
            "in_team",
            background=COLORS["green_soft"],
            foreground=COLORS["green_hover"],
        )
        self.avail_tree.tag_configure(
            "disabled_row",
            foreground=COLORS["muted"],
        )

        avail_scroll = ttk.Scrollbar(
            left_card, orient=tk.VERTICAL, command=self.avail_tree.yview
        )
        self.avail_tree.configure(yscrollcommand=avail_scroll.set)
        self.avail_tree.grid(row=2, column=0, sticky="nsew")
        avail_scroll.grid(row=2, column=1, sticky="ns")

        # CENTER CONTROLS
        center_frame = ttk.Frame(self, style="Main.TFrame", padding=(10, 0))
        center_frame.grid(row=0, column=1, sticky="ns")

        spacer_top = ttk.Frame(center_frame, style="Main.TFrame")
        spacer_top.pack(expand=True)

        self.add_btn = ttk.Button(
            center_frame,
            text="Add →",
            style="Primary.TButton",
            width=13,
            command=self._handle_add_selected,
        )
        self.add_btn.pack(pady=6)

        self.remove_btn = ttk.Button(
            center_frame,
            text="← Remove",
            style="Secondary.TButton",
            width=13,
            command=self._handle_remove_selected,
        )
        self.remove_btn.pack(pady=6)

        self.details_btn = ttk.Button(
            center_frame,
            text="Player Details",
            style="Secondary.TButton",
            width=13,
            command=self._handle_view_details,
        )
        self.details_btn.pack(pady=(14, 6))

        spacer_bottom = ttk.Frame(center_frame, style="Main.TFrame")
        spacer_bottom.pack(expand=True)

        # RIGHT PANEL: Selected Team Players
        right_card = ttk.Frame(self, style="Card.TFrame", padding=14)
        right_card.grid(row=0, column=2, sticky="nsew")
        right_card.columnconfigure(0, weight=1)
        right_card.rowconfigure(2, weight=1)

        self.team_name_label = tk.Label(
            right_card,
            text="No Team Selected",
            bg=COLORS["navy"],
            fg="#FFFFFF",
            font=FONTS["section"],
            anchor=tk.W,
            padx=12,
            pady=8,
        )
        self.team_name_label.grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8)
        )

        right_sub = ttk.Frame(right_card, style="Card.TFrame")
        right_sub.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Label(
            right_sub, text="Selected Team Players", style="CardTitle.TLabel"
        ).pack(side=tk.LEFT)
        ttk.Label(
            right_sub,
            text="Double-click or ← Remove",
            style="Muted.TLabel",
        ).pack(side=tk.RIGHT)

        sel_cols = ("player", "category", "value")
        self.selected_tree = ttk.Treeview(
            right_card, columns=sel_cols, show="headings", selectmode="browse"
        )
        self.selected_tree.heading("player", text="Player")
        self.selected_tree.heading("category", text="Category")
        self.selected_tree.heading("value", text="Value")

        self.selected_tree.column("player", width=180, anchor=tk.W)
        self.selected_tree.column("category", width=95, anchor=tk.CENTER)
        self.selected_tree.column("value", width=85, anchor=tk.CENTER)

        sel_scroll = ttk.Scrollbar(
            right_card, orient=tk.VERTICAL, command=self.selected_tree.yview
        )
        self.selected_tree.configure(yscrollcommand=sel_scroll.set)
        self.selected_tree.grid(row=2, column=0, sticky="nsew")
        sel_scroll.grid(row=2, column=1, sticky="ns")

        # Bindings
        self.avail_tree.bind("<<TreeviewSelect>>", self._on_avail_select)
        self.avail_tree.bind("<Double-Button-1>", lambda _e: self._handle_add_selected())
        self.avail_tree.bind("<Button-3>", self._on_avail_right_click)

        self.selected_tree.bind("<<TreeviewSelect>>", self._on_selected_select)
        self.selected_tree.bind(
            "<Double-Button-1>", lambda _e: self._handle_remove_selected()
        )
        self.selected_tree.bind("<Delete>", lambda _e: self._handle_remove_selected())
        self.selected_tree.bind("<Button-3>", self._on_selected_right_click)

        # Context menus
        self._avail_menu = tk.Menu(self, tearoff=0)
        self._avail_menu.add_command(
            label="Add to Team", command=self._handle_add_selected
        )
        self._avail_menu.add_command(
            label="View Player Details", command=self._handle_view_details
        )

        self._selected_menu = tk.Menu(self, tearoff=0)
        self._selected_menu.add_command(
            label="Remove from Team", command=self._handle_remove_selected
        )
        self._selected_menu.add_command(
            label="View Player Details", command=self._handle_view_details
        )

    def get_current_category(self) -> str:
        return self.category_var.get()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        state_flag = "!disabled" if enabled else "disabled"
        for rb in self.radio_buttons:
            rb.state([state_flag])
        self.add_btn.state([state_flag])
        self.remove_btn.state([state_flag])
        self._update_details_button_state()

    def _update_details_button_state(self) -> None:
        if self._highlighted_player is not None:
            self.details_btn.state(["!disabled"])
        else:
            self.details_btn.state(["disabled"])

    def refresh(
        self,
        available_players: Sequence[Player],
        selected_players: Sequence[Player],
        team_name: Optional[str],
        team_active: bool,
    ) -> None:
        """Refresh both lists and team header state."""
        self.set_enabled(team_active)

        if team_active and team_name:
            self.team_name_label.configure(
                text=f"Team Name: {team_name}", bg=COLORS["navy"]
            )
        else:
            self.team_name_label.configure(
                text="No Team Selected (Create or Open a Team)",
                bg=COLORS["muted"],
            )

        selected_ids = {p.id for p in selected_players}

        self.avail_tree.delete(*self.avail_tree.get_children())
        self._available_by_iid.clear()
        for player in available_players:
            iid = f"avail_{player.id}"
            self._available_by_iid[iid] = player
            in_team = player.id in selected_ids
            status = "Selected" if in_team else "Available"
            tags = ()
            if not team_active:
                tags = ("disabled_row",)
            elif in_team:
                tags = ("in_team",)
            self.avail_tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    player.player,
                    player.value,
                    player.matches,
                    player.runs,
                    status,
                ),
                tags=tags,
            )

        self.selected_tree.delete(*self.selected_tree.get_children())
        self._selected_by_iid.clear()
        for player in selected_players:
            iid = f"sel_{player.id}"
            self._selected_by_iid[iid] = player
            self.selected_tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(player.player, player.ui_category, player.value),
            )

        self._highlighted_player = None
        self._update_details_button_state()
        if self.on_player_highlight:
            self.on_player_highlight(None)

    def _handle_category_select(self) -> None:
        if not self._enabled:
            return
        self.on_category_change(self.category_var.get())

    def _on_avail_select(self, _event=None) -> None:
        sel = self.avail_tree.selection()
        if sel and sel[0] in self._available_by_iid:
            player = self._available_by_iid[sel[0]]
            self._highlighted_player = player
            self._update_details_button_state()
            if self.on_player_highlight:
                self.on_player_highlight(player)

    def _on_selected_select(self, _event=None) -> None:
        sel = self.selected_tree.selection()
        if sel and sel[0] in self._selected_by_iid:
            player = self._selected_by_iid[sel[0]]
            self._highlighted_player = player
            self._update_details_button_state()
            if self.on_player_highlight:
                self.on_player_highlight(player)

    def _handle_add_selected(self) -> None:
        if not self._enabled:
            return
        sel = self.avail_tree.selection()
        if not sel or sel[0] not in self._available_by_iid:
            return
        self.on_add_player(self._available_by_iid[sel[0]])

    def _handle_remove_selected(self) -> None:
        if not self._enabled:
            return
        sel = self.selected_tree.selection()
        if not sel or sel[0] not in self._selected_by_iid:
            return
        self.on_remove_player(self._selected_by_iid[sel[0]])

    def _handle_view_details(self) -> None:
        if self._highlighted_player is not None:
            self.on_view_details(self._highlighted_player)

    def _on_avail_right_click(self, event: tk.Event) -> None:
        iid = self.avail_tree.identify_row(event.y)
        if iid and iid in self._available_by_iid:
            self.avail_tree.selection_set(iid)
            self._on_avail_select()
            self._avail_menu.entryconfigure(
                "Add to Team", state=tk.NORMAL if self._enabled else tk.DISABLED
            )
            self._avail_menu.tk_popup(event.x_root, event.y_root)

    def _on_selected_right_click(self, event: tk.Event) -> None:
        iid = self.selected_tree.identify_row(event.y)
        if iid and iid in self._selected_by_iid:
            self.selected_tree.selection_set(iid)
            self._on_selected_select()
            self._selected_menu.entryconfigure(
                "Remove from Team",
                state=tk.NORMAL if self._enabled else tk.DISABLED,
            )
            self._selected_menu.tk_popup(event.x_root, event.y_root)
