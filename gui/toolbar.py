"""
Toolbar — Top horizontal action bar with app branding and primary actions.
Replaces the file input and export sections from the old Sidebar.
"""

import customtkinter as ctk
from typing import Callable, Optional

from gui.theme import Colors, Fonts, Spacing, Sizing


class Toolbar(ctk.CTkFrame):

    def __init__(self, parent, callbacks: dict = None, **kwargs):
        super().__init__(
            parent,
            fg_color=Colors.BG_ELEVATED,
            corner_radius=0,
            height=Sizing.TOOLBAR_HEIGHT,
            **kwargs,
        )
        self.pack_propagate(False)
        self._callbacks = callbacks or {}
        self._build_ui()

    def _build_ui(self):
        """Build the toolbar layout."""
        # ── Left: App Branding ──
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.pack(side="left", padx=(Spacing.LG, Spacing.XL))

        try:
            import os
            from PIL import Image
            icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "icon.png")
            if os.path.exists(icon_path):
                icon_img = ctk.CTkImage(Image.open(icon_path), size=(24, 24))
                ctk.CTkLabel(brand, text="", image=icon_img).pack(side="left", padx=(0, Spacing.XS))
        except Exception:
            pass

        ctk.CTkLabel(
            brand,
            text="IMATE",
            font=("Segoe UI", 18, "bold"),
            text_color=Colors.ACCENT_PRIMARY,
        ).pack(side="left")

        ctk.CTkLabel(
            brand,
            text="  Image Privacy Tool",
            font=Fonts.SMALL,
            text_color=Colors.TEXT_MUTED,
        ).pack(side="left")

        # ── Separator ──
        self._add_separator()

        # ── File Actions ──
        file_frame = ctk.CTkFrame(self, fg_color="transparent")
        file_frame.pack(side="left", padx=Spacing.SM)

        self._btn_open = ctk.CTkButton(
            file_frame,
            text="📄 Open Image",
            font=Fonts.SMALL,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY,
            height=Sizing.BUTTON_HEIGHT_SM,
            width=120,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('open_file'),
        )
        self._btn_open.pack(side="left", padx=(0, Spacing.XS))

        self._btn_batch = ctk.CTkButton(
            file_frame,
            text="📁 Batch",
            font=Fonts.SMALL,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY,
            height=Sizing.BUTTON_HEIGHT_SM,
            width=90,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('open_folder'),
        )
        self._btn_batch.pack(side="left")

        # ── File Info Label ──
        self._file_label = ctk.CTkLabel(
            self,
            text="No file loaded",
            font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
            anchor="w",
        )
        self._file_label.pack(side="left", padx=Spacing.LG, fill="x", expand=True)

        # ── Right: Process & Save ──
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.pack(side="right", padx=Spacing.LG)

        self._btn_save = ctk.CTkButton(
            action_frame,
            text="💾 Save",
            font=Fonts.BODY_BOLD,
            fg_color="#238636",
            hover_color="#2ea043",
            text_color=Colors.TEXT_ON_ACCENT,
            height=Sizing.BUTTON_HEIGHT_SM,
            width=100,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('save'),
        )
        self._btn_save.pack(side="right", padx=(Spacing.SM, 0))

        self._btn_process = ctk.CTkButton(
            action_frame,
            text="⚡ Process",
            font=Fonts.BODY_BOLD,
            fg_color=Colors.ACCENT_PRIMARY,
            hover_color="#4090e0",
            text_color=Colors.TEXT_ON_ACCENT,
            height=Sizing.BUTTON_HEIGHT_SM,
            width=120,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('process'),
        )
        self._btn_process.pack(side="right")

    def _add_separator(self):
        """Add a vertical separator line."""
        sep = ctk.CTkFrame(self, fg_color=Colors.BORDER, width=1, height=28)
        sep.pack(side="left", padx=Spacing.SM)
        sep.pack_propagate(False)

    def _invoke(self, callback_name: str):
        """Invoke a registered callback."""
        if callback_name in self._callbacks:
            self._callbacks[callback_name]()

    def set_file_label(self, text: str):
        """Update the current file label."""
        self._file_label.configure(text=text, text_color=Colors.TEXT_PRIMARY)

    def set_processing_state(self, is_processing: bool):
        """Toggle UI state during processing."""
        state = "disabled" if is_processing else "normal"
        self._btn_process.configure(state=state)
        self._btn_save.configure(state=state)
        self._btn_open.configure(state=state)

        if is_processing:
            self._btn_process.configure(text="⏳ Processing...")
        else:
            self._btn_process.configure(text="⚡ Process")
