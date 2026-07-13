"""
Bottom Panel — Horizontal tabbed panel containing all settings, metadata,
analysis tools, and custom metadata injection.
Replaces the old vertical Sidebar and right-panel MetadataViewer.
"""

import customtkinter as ctk
from typing import Callable, Optional

from gui.theme import Colors, Fonts, Spacing, Sizing
from core.face_anonymizer import AnonymizeMethod


class BottomPanel(ctk.CTkFrame):
    """
    Bottom tabbed panel with four tabs:
    - ⚙️ Settings: Metadata removal, face detection, text redaction
    - 🔍 Metadata: Scrollable metadata inspector
    - 🔬 Analysis: Stego, watermark, hash tools
    - ✏️ Inject: Custom metadata injection
    """

    def __init__(self, parent, callbacks: dict = None, height=None, **kwargs):
        super().__init__(
            parent,
            fg_color=Colors.BG_CARD,
            corner_radius=0,
            height=height or Sizing.BOTTOM_PANEL_HEIGHT,
            **kwargs,
        )
        self.pack_propagate(False)
        self._callbacks = callbacks or {}
        self._build_ui()

    def _build_ui(self):
        """Build the tabbed panel."""
        self._tabview = ctk.CTkTabview(
            self,
            fg_color=Colors.BG_CARD,
            segmented_button_fg_color=Colors.BG_ELEVATED,
            segmented_button_selected_color=Colors.BG_SELECTED,
            segmented_button_selected_hover_color=Colors.BG_HOVER,
            segmented_button_unselected_color=Colors.BG_ELEVATED,
            segmented_button_unselected_hover_color=Colors.BG_HOVER,
            text_color=Colors.TEXT_PRIMARY,
            corner_radius=0,
        )
        self._tabview.pack(fill="both", expand=True)

        # Create tabs
        self._tabview.add("⚙️ Settings")
        self._tabview.add("🔍 Metadata")
        self._tabview.add("🔬 Analysis")
        self._tabview.add("✏️ Inject")

        self._build_settings_tab()
        self._build_metadata_tab()
        self._build_analysis_tab()
        self._build_inject_tab()

    # ─────────────────────────────────────────────────────────────
    # ⚙️ SETTINGS TAB
    # ─────────────────────────────────────────────────────────────

    def _build_settings_tab(self):
        """Build the settings tab with horizontal card layout."""
        tab = self._tabview.tab("⚙️ Settings")

        # Horizontal container for the 3 cards
        cards_frame = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        cards_frame.pack(fill="both", expand=True, padx=Spacing.SM, pady=Spacing.SM)
        cards_frame.columnconfigure(0, weight=1)
        cards_frame.columnconfigure(1, weight=1)
        cards_frame.columnconfigure(2, weight=1)
        cards_frame.rowconfigure(0, weight=1)

        # ── Card 1: Metadata Removal ──
        meta_card = self._make_card(cards_frame, "🗑️ Metadata Removal")
        meta_card.grid(row=0, column=0, sticky="nsew", padx=(0, Spacing.XS))

        self.var_strip_all = ctk.BooleanVar(value=True)
        self._add_toggle(meta_card, "Remove ALL Metadata", self.var_strip_all,
                         command=self._on_strip_all_toggle)

        self.var_strip_gps = ctk.BooleanVar(value=True)
        self._switch_gps = self._add_toggle(meta_card, "GPS / Location", self.var_strip_gps)

        self.var_strip_camera = ctk.BooleanVar(value=True)
        self._switch_camera = self._add_toggle(meta_card, "Camera Info", self.var_strip_camera)

        self.var_strip_datetime = ctk.BooleanVar(value=True)
        self._switch_datetime = self._add_toggle(meta_card, "Timestamps", self.var_strip_datetime)

        self.var_strip_thumbnail = ctk.BooleanVar(value=True)
        self._switch_thumbnail = self._add_toggle(meta_card, "Thumbnails", self.var_strip_thumbnail)

        self.var_strip_icc = ctk.BooleanVar(value=True)
        self._switch_icc = self._add_toggle(meta_card, "Color Profiles", self.var_strip_icc)

        self.var_strip_software = ctk.BooleanVar(value=True)
        self._switch_software = self._add_toggle(meta_card, "Software Info", self.var_strip_software)

        # ── Card 2: Face Detection ──
        face_card = self._make_card(cards_frame, "👤 Face Anonymization")
        face_card.grid(row=0, column=1, sticky="nsew", padx=Spacing.XS)

        self.var_face_enabled = ctk.BooleanVar(value=True)
        self._add_toggle(face_card, "Enable Face Detection", self.var_face_enabled)

        # Confidence slider
        conf_row = ctk.CTkFrame(face_card, fg_color="transparent")
        conf_row.pack(fill="x", padx=Spacing.SM, pady=(Spacing.XS, 0))

        ctk.CTkLabel(conf_row, text="Confidence", font=Fonts.TINY,
                     text_color=Colors.TEXT_SECONDARY).pack(side="left")

        self._conf_label = ctk.CTkLabel(conf_row, text="50%", font=Fonts.MONO_SMALL,
                                        text_color=Colors.TEXT_MUTED)
        self._conf_label.pack(side="right")

        self.var_confidence = ctk.DoubleVar(value=0.5)
        ctk.CTkSlider(
            face_card, from_=0.1, to=1.0, variable=self.var_confidence,
            fg_color=Colors.BG_DARK, progress_color=Colors.ACCENT_PRIMARY,
            button_color=Colors.TEXT_PRIMARY, button_hover_color=Colors.ACCENT_PRIMARY,
            command=self._on_confidence_change,
        ).pack(fill="x", padx=Spacing.SM, pady=(0, Spacing.XS))

        # Anonymization method
        ctk.CTkLabel(face_card, text="Method", font=Fonts.TINY,
                     text_color=Colors.TEXT_SECONDARY).pack(padx=Spacing.SM, anchor="w")

        self.var_anon_method = ctk.StringVar(value=AnonymizeMethod.GAUSSIAN_BLUR.value)
        ctk.CTkOptionMenu(
            face_card,
            values=[m.value for m in AnonymizeMethod],
            variable=self.var_anon_method,
            fg_color=Colors.BG_DARK, button_color=Colors.BG_HOVER,
            button_hover_color=Colors.BORDER, dropdown_fg_color=Colors.BG_CARD,
            dropdown_hover_color=Colors.BG_HOVER, dropdown_text_color=Colors.TEXT_PRIMARY,
            text_color=Colors.TEXT_PRIMARY, font=Fonts.SMALL,
        ).pack(fill="x", padx=Spacing.SM, pady=(0, Spacing.XS))

        # Intensity slider
        int_row = ctk.CTkFrame(face_card, fg_color="transparent")
        int_row.pack(fill="x", padx=Spacing.SM, pady=(Spacing.XS, 0))

        ctk.CTkLabel(int_row, text="Intensity", font=Fonts.TINY,
                     text_color=Colors.TEXT_SECONDARY).pack(side="left")

        self.var_intensity = ctk.IntVar(value=51)
        ctk.CTkSlider(
            face_card, from_=5, to=101, variable=self.var_intensity,
            fg_color=Colors.BG_DARK, progress_color=Colors.ACCENT_PURPLE,
            button_color=Colors.TEXT_PRIMARY, button_hover_color=Colors.ACCENT_PURPLE,
        ).pack(fill="x", padx=Spacing.SM, pady=(0, Spacing.XS))

        # Detect Faces button
        ctk.CTkButton(
            face_card, text="🔍 Detect Faces",
            font=Fonts.SMALL, fg_color=Colors.BG_HOVER, hover_color=Colors.BORDER,
            text_color=Colors.ACCENT_PRIMARY, height=Sizing.BUTTON_HEIGHT_SM,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('detect_faces'),
        ).pack(fill="x", padx=Spacing.SM, pady=Spacing.XS)

        # ── Card 3: Text Redaction ──
        text_card = self._make_card(cards_frame, "📝 Text Redaction")
        text_card.grid(row=0, column=2, sticky="nsew", padx=(Spacing.XS, 0))

        self.var_text_redact = ctk.BooleanVar(value=False)
        self._add_toggle(text_card, "Enable Text Detection", self.var_text_redact)

        ctk.CTkLabel(
            text_card,
            text="Detects and blurs visible text\n(names, addresses, plates, etc.)",
            font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
            justify="left",
        ).pack(padx=Spacing.SM, anchor="w", pady=Spacing.XS)

        ctk.CTkButton(
            text_card, text="🔍 Detect Text",
            font=Fonts.SMALL, fg_color=Colors.BG_HOVER, hover_color=Colors.BORDER,
            text_color=Colors.ACCENT_ORANGE, height=Sizing.BUTTON_HEIGHT_SM,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('detect_text'),
        ).pack(fill="x", padx=Spacing.SM, pady=Spacing.XS)

    # ─────────────────────────────────────────────────────────────
    # 🔍 METADATA TAB
    # ─────────────────────────────────────────────────────────────

    def _build_metadata_tab(self):
        """Build the metadata inspector tab (embedded MetadataViewer)."""
        tab = self._tabview.tab("🔍 Metadata")

        # Header row
        header = ctk.CTkFrame(tab, fg_color="transparent", height=28)
        header.pack(fill="x", padx=Spacing.SM)
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text="🔍 Metadata Inspector", font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY,
        ).pack(side="left")

        self._tag_count_label = ctk.CTkLabel(
            header, text="", font=Fonts.TINY, text_color=Colors.TEXT_MUTED,
        )
        self._tag_count_label.pack(side="right")

        # Scrollable content
        self._meta_scroll = ctk.CTkScrollableFrame(
            tab, fg_color=Colors.BG_CARD,
            scrollbar_button_color=Colors.SCROLLBAR_FG,
            scrollbar_button_hover_color=Colors.ACCENT_PRIMARY,
            orientation="vertical",
        )
        self._meta_scroll.pack(fill="both", expand=True, padx=Spacing.SM, pady=(0, Spacing.SM))

        self._meta_empty_label = ctk.CTkLabel(
            self._meta_scroll, text="📂 Open an image to view its metadata",
            font=Fonts.BODY, text_color=Colors.TEXT_MUTED,
        )
        self._meta_empty_label.pack(expand=True, pady=Spacing.XL)

    # ─────────────────────────────────────────────────────────────
    # 🔬 ANALYSIS TAB
    # ─────────────────────────────────────────────────────────────

    def _build_analysis_tab(self):
        """Build the analysis tools tab."""
        tab = self._tabview.tab("🔬 Analysis")

        container = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=Spacing.SM, pady=Spacing.SM)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)
        container.columnconfigure(2, weight=1)
        container.rowconfigure(0, weight=1)

        # Stego card
        stego_card = self._make_card(container, "🕵️ Steganography Scanner")
        stego_card.grid(row=0, column=0, sticky="nsew", padx=(0, Spacing.XS))

        ctk.CTkLabel(
            stego_card, text="Analyze image for hidden\ndata or steganographic content",
            font=Fonts.TINY, text_color=Colors.TEXT_MUTED, justify="left",
        ).pack(padx=Spacing.SM, anchor="w", pady=Spacing.XS)

        ctk.CTkButton(
            stego_card, text="🕵️ Run Scan",
            font=Fonts.SMALL, fg_color=Colors.ACCENT_PURPLE, hover_color="#a070e0",
            text_color=Colors.TEXT_ON_ACCENT, height=Sizing.BUTTON_HEIGHT_SM,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('stego_scan'),
        ).pack(fill="x", padx=Spacing.SM, pady=Spacing.SM)

        # Watermark card
        wm_card = self._make_card(container, "💧 Watermark Detector")
        wm_card.grid(row=0, column=1, sticky="nsew", padx=Spacing.XS)

        ctk.CTkLabel(
            wm_card, text="Check for invisible or visible\nwatermarks embedded in image",
            font=Fonts.TINY, text_color=Colors.TEXT_MUTED, justify="left",
        ).pack(padx=Spacing.SM, anchor="w", pady=Spacing.XS)

        ctk.CTkButton(
            wm_card, text="💧 Check Watermark",
            font=Fonts.SMALL, fg_color=Colors.ACCENT_YELLOW, hover_color="#c08a18",
            text_color=Colors.BG_DARK, height=Sizing.BUTTON_HEIGHT_SM,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('watermark_scan'),
        ).pack(fill="x", padx=Spacing.SM, pady=Spacing.SM)

        # Hash card
        hash_card = self._make_card(container, "#️⃣ Hash Generator")
        hash_card.grid(row=0, column=2, sticky="nsew", padx=(Spacing.XS, 0))

        ctk.CTkLabel(
            hash_card, text="Generate SHA-256, MD5, and\nother integrity hashes for file",
            font=Fonts.TINY, text_color=Colors.TEXT_MUTED, justify="left",
        ).pack(padx=Spacing.SM, anchor="w", pady=Spacing.XS)

        ctk.CTkButton(
            hash_card, text="#️⃣ Generate Hashes",
            font=Fonts.SMALL, fg_color=Colors.ACCENT_GREEN, hover_color="#2ea043",
            text_color=Colors.BG_DARK, height=Sizing.BUTTON_HEIGHT_SM,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('generate_hash'),
        ).pack(fill="x", padx=Spacing.SM, pady=Spacing.SM)

    # ─────────────────────────────────────────────────────────────
    # ✏️ INJECT TAB
    # ─────────────────────────────────────────────────────────────

    def _build_inject_tab(self):
        """Build the custom metadata injection tab."""
        tab = self._tabview.tab("✏️ Inject")

        self.var_inject_enabled = ctk.BooleanVar(value=False)
        self._add_toggle(tab, "Enable Custom Metadata Injection", self.var_inject_enabled)

        # Horizontal fields grid
        fields_frame = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        fields_frame.pack(fill="both", expand=True, padx=Spacing.SM, pady=Spacing.SM)

        fields = [
            ("Make", "Camera Make"),
            ("Model", "Camera Model"),
            ("Software", "Software"),
            ("Artist", "Artist"),
            ("Copyright", "Copyright"),
            ("DateTime", "Date (YYYY:MM:DD HH:MM:SS)"),
        ]

        self._injection_fields = {}
        # 2 rows × 3 columns
        for i, (field_key, placeholder) in enumerate(fields):
            row = i // 3
            col = i % 3
            fields_frame.columnconfigure(col, weight=1)

            cell = ctk.CTkFrame(fields_frame, fg_color="transparent")
            cell.grid(row=row, column=col, sticky="ew", padx=Spacing.XS, pady=Spacing.XS)

            ctk.CTkLabel(
                cell, text=field_key, font=Fonts.TINY,
                text_color=Colors.TEXT_SECONDARY,
            ).pack(anchor="w")

            entry = ctk.CTkEntry(
                cell, placeholder_text=placeholder, font=Fonts.SMALL,
                fg_color=Colors.BG_INPUT, border_color=Colors.BORDER,
                text_color=Colors.TEXT_PRIMARY,
                placeholder_text_color=Colors.TEXT_MUTED,
                height=28, corner_radius=4,
            )
            entry.pack(fill="x")
            self._injection_fields[field_key] = entry

    # ─────────────────────────────────────────────────────────────
    # METADATA DISPLAY (replaces MetadataViewer)
    # ─────────────────────────────────────────────────────────────

    def display_metadata(self, metadata):
        """Display parsed metadata in the Metadata tab."""
        from core.metadata import SENSITIVE_TAGS

        # Clear existing
        for widget in self._meta_scroll.winfo_children():
            widget.destroy()

        total = metadata.total_tags
        sensitive = len(metadata.sensitive_tags_found)
        count_text = f"{total} tags"
        if sensitive > 0:
            count_text += f" • ⚠️ {sensitive} sensitive"
        self._tag_count_label.configure(text=count_text)

        if total == 0:
            ctk.CTkLabel(
                self._meta_scroll, text="✅ No metadata found — This image is clean!",
                font=Fonts.BODY, text_color=Colors.ACCENT_GREEN,
            ).pack(expand=True, pady=Spacing.XL)
            return

        # Use a horizontal flow: each category is a card
        # But since metadata can be long, we use a vertical scrollable list
        for cat_name, category in metadata.categories.items():
            if not category.tags:
                continue

            is_sensitive = category.is_sensitive
            header_color = Colors.ACCENT_RED if is_sensitive else Colors.ACCENT_PRIMARY

            # Category header
            hdr = ctk.CTkFrame(self._meta_scroll, fg_color=Colors.BG_ELEVATED,
                               corner_radius=Sizing.CORNER_RADIUS)
            hdr.pack(fill="x", padx=Spacing.XS, pady=(Spacing.SM, Spacing.XS))

            ctk.CTkLabel(hdr, text=cat_name, font=Fonts.BODY_BOLD,
                         text_color=header_color).pack(side="left", padx=Spacing.MD, pady=Spacing.XS)
            ctk.CTkLabel(hdr, text=f"({len(category.tags)})", font=Fonts.TINY,
                         text_color=Colors.TEXT_MUTED).pack(side="right", padx=Spacing.MD)

            # Tags in a compact row
            for tag_name, tag_value in category.tags.items():
                is_sens = tag_name in SENSITIVE_TAGS
                name_color = Colors.ACCENT_RED if is_sens else Colors.TEXT_SECONDARY
                val_color = Colors.ACCENT_YELLOW if is_sens else Colors.TEXT_PRIMARY

                row = ctk.CTkFrame(self._meta_scroll, fg_color="transparent", height=22)
                row.pack(fill="x", padx=Spacing.LG)
                row.pack_propagate(False)

                ctk.CTkLabel(
                    row, text=f"{'⚠️ ' if is_sens else ''}{tag_name}:",
                    font=Fonts.SMALL, text_color=name_color, anchor="w", width=140,
                ).pack(side="left")

                display_val = str(tag_value)
                if len(display_val) > 80:
                    display_val = display_val[:77] + "..."
                ctk.CTkLabel(
                    row, text=display_val, font=Fonts.MONO_SMALL,
                    text_color=val_color, anchor="w",
                ).pack(side="left", fill="x", expand=True)

        # GPS section
        if metadata.has_gps and metadata.gps_coordinates:
            lat, lon = metadata.gps_coordinates
            gps_frame = ctk.CTkFrame(
                self._meta_scroll, fg_color=Colors.BG_ELEVATED,
                corner_radius=Sizing.CORNER_RADIUS, border_width=1,
                border_color=Colors.ACCENT_RED,
            )
            gps_frame.pack(fill="x", padx=Spacing.XS, pady=Spacing.SM)

            ctk.CTkLabel(gps_frame, text="⚠️ GPS Location Found",
                         font=Fonts.BODY_BOLD, text_color=Colors.ACCENT_RED,
                         ).pack(padx=Spacing.MD, pady=(Spacing.XS, 0))
            ctk.CTkLabel(gps_frame, text=f"Lat: {lat:.6f}  |  Lon: {lon:.6f}",
                         font=Fonts.MONO, text_color=Colors.TEXT_PRIMARY,
                         ).pack(padx=Spacing.MD, pady=Spacing.XS)

        # Auto-switch to metadata tab
        try:
            self._tabview.set("🔍 Metadata")
        except Exception:
            pass

    # ─────────────────────────────────────────────────────────────
    # HELPERS
    # ─────────────────────────────────────────────────────────────

    def _make_card(self, parent, title: str) -> ctk.CTkFrame:
        """Create a styled card frame with a title."""
        card = ctk.CTkFrame(
            parent, fg_color=Colors.BG_ELEVATED,
            corner_radius=Sizing.CORNER_RADIUS,
            border_width=1, border_color=Colors.BORDER_SUBTLE,
        )

        ctk.CTkLabel(
            card, text=title, font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY,
        ).pack(padx=Spacing.SM, pady=(Spacing.SM, Spacing.XS), anchor="w")

        return card

    def _add_toggle(self, parent, text: str, variable: ctk.BooleanVar,
                    command=None) -> ctk.CTkSwitch:
        """Add a compact toggle switch."""
        switch = ctk.CTkSwitch(
            parent, text=text, variable=variable, font=Fonts.SMALL,
            text_color=Colors.TEXT_PRIMARY, fg_color=Colors.BG_DARK,
            progress_color=Colors.ACCENT_GREEN,
            button_color=Colors.TEXT_SECONDARY,
            button_hover_color=Colors.TEXT_PRIMARY,
            command=command,
        )
        switch.pack(padx=Spacing.SM, pady=Spacing.XS, anchor="w")
        return switch

    def _invoke(self, callback_name: str):
        """Invoke a registered callback."""
        if callback_name in self._callbacks:
            self._callbacks[callback_name]()

    def _on_strip_all_toggle(self):
        """When 'Remove ALL' is toggled, set all sub-toggles."""
        state = self.var_strip_all.get()
        for var in [self.var_strip_gps, self.var_strip_camera, self.var_strip_datetime,
                    self.var_strip_thumbnail, self.var_strip_icc, self.var_strip_software]:
            var.set(state)

    def _on_confidence_change(self, value):
        """Update confidence label."""
        self._conf_label.configure(text=f"{int(value * 100)}%")

    def get_injection_data(self) -> dict:
        """Get custom metadata injection values."""
        data = {}
        for key, entry in self._injection_fields.items():
            value = entry.get().strip()
            if value:
                data[key] = value
        return data
