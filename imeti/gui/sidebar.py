import customtkinter as ctk
from typing import Callable, Optional

from imeti.gui.theme import Colors, Fonts, Spacing, Sizing
from imeti.core.face_anonymizer import AnonymizeMethod


class Sidebar(ctk.CTkFrame):

    def __init__(self, parent, callbacks: dict = None, **kwargs):
        super().__init__(
            parent,
            fg_color=Colors.BG_ELEVATED,
            corner_radius=0,
            width=Sizing.SIDEBAR_WIDTH,
            **kwargs,
        )
        self.pack_propagate(False)

        self._callbacks = callbacks or {}
        self._build_ui()

    def _build_ui(self):
        self._scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=Colors.BG_ELEVATED,
            scrollbar_button_color=Colors.SCROLLBAR_FG,
            scrollbar_button_hover_color=Colors.ACCENT_PRIMARY,
        )
        self._scroll.pack(fill="both", expand=True)

        self._add_app_header()

        self._add_divider()

        self._add_file_section()
        self._add_divider()

        self._add_metadata_section()
        self._add_divider()

        self._add_face_section()
        self._add_divider()

        self._add_text_section()
        self._add_divider()

        self._add_analysis_section()
        self._add_divider()

        self._add_stego_sanitize_section()
        self._add_divider()

        self._add_injection_section()
        self._add_divider()

        self._add_export_section()


    def _add_app_header(self):
        header = ctk.CTkFrame(self._scroll, fg_color="transparent")
        header.pack(fill="x", padx=Spacing.LG, pady=(Spacing.LG, Spacing.SM))

        ctk.CTkLabel(
            header,
            text="Imeti",
            font=("Segoe UI", 21, "bold"),
            text_color=Colors.ACCENT_PRIMARY,
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Image Privacy Tool",
            font=Fonts.SMALL,
            text_color=Colors.TEXT_MUTED,
        ).pack(anchor="w")


    def _add_file_section(self):
        self._add_section_header("📂 FILE INPUT")

        frame = ctk.CTkFrame(self._scroll, fg_color="transparent")
        frame.pack(fill="x", padx=Spacing.LG, pady=Spacing.XS)

        self._btn_open = ctk.CTkButton(
            frame,
            text="📄 Open Image",
            font=Fonts.BODY,
            fg_color=Colors.ACCENT_PRIMARY,
            hover_color="#4090e0",
            text_color=Colors.TEXT_ON_ACCENT,
            height=Sizing.BUTTON_HEIGHT,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('open_file'),
        )
        self._btn_open.pack(fill="x", pady=(0, Spacing.XS))

        self._btn_batch = ctk.CTkButton(
            frame,
            text="📁 Open Folder (Batch)",
            font=Fonts.BODY,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY,
            height=Sizing.BUTTON_HEIGHT,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('open_folder'),
        )
        self._btn_batch.pack(fill="x")

        self._file_label = ctk.CTkLabel(
            self._scroll,
            text="No file loaded",
            font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
            wraplength=Sizing.SIDEBAR_WIDTH - 40,
        )
        self._file_label.pack(padx=Spacing.LG, pady=(Spacing.XS, 0), anchor="w")


    def _add_metadata_section(self):
        self._add_section_header("🗑️ METADATA REMOVAL")

        self.var_strip_all = ctk.BooleanVar(value=True)
        self._switch_strip_all = self._add_toggle(
            "Remove ALL Metadata", self.var_strip_all,
            command=self._on_strip_all_toggle,
        )

        self.var_strip_gps = ctk.BooleanVar(value=True)
        self._switch_gps = self._add_toggle("Remove GPS / Location", self.var_strip_gps)

        self.var_strip_camera = ctk.BooleanVar(value=True)
        self._switch_camera = self._add_toggle("Remove Camera Info", self.var_strip_camera)

        self.var_strip_datetime = ctk.BooleanVar(value=True)
        self._switch_datetime = self._add_toggle("Remove Timestamps", self.var_strip_datetime)

        self.var_strip_thumbnail = ctk.BooleanVar(value=True)
        self._switch_thumbnail = self._add_toggle("Remove Thumbnails", self.var_strip_thumbnail)

        self.var_strip_icc = ctk.BooleanVar(value=True)
        self._switch_icc = self._add_toggle("Remove Color Profiles", self.var_strip_icc)

        self.var_strip_software = ctk.BooleanVar(value=True)
        self._switch_software = self._add_toggle("Remove Software Info", self.var_strip_software)

    def _on_strip_all_toggle(self):
        state = self.var_strip_all.get()
        for var in [self.var_strip_gps, self.var_strip_camera, self.var_strip_datetime,
                    self.var_strip_thumbnail, self.var_strip_icc, self.var_strip_software]:
            var.set(state)


    def _add_face_section(self):
        self._add_section_header("👤 FACE ANONYMIZATION")

        self.var_face_enabled = ctk.BooleanVar(value=True)
        self._add_toggle("Enable Face Detection", self.var_face_enabled)

        ctk.CTkLabel(
            self._scroll,
            text="Detection Confidence",
            font=Fonts.TINY,
            text_color=Colors.TEXT_SECONDARY,
        ).pack(padx=Spacing.LG, pady=(Spacing.SM, 0), anchor="w")

        self.var_confidence = ctk.DoubleVar(value=0.5)
        self._conf_slider = ctk.CTkSlider(
            self._scroll,
            from_=0.1, to=1.0,
            variable=self.var_confidence,
            fg_color=Colors.BG_DARK,
            progress_color=Colors.ACCENT_PRIMARY,
            button_color=Colors.TEXT_PRIMARY,
            button_hover_color=Colors.ACCENT_PRIMARY,
            width=200,
            command=self._on_confidence_change,
        )
        self._conf_slider.pack(padx=Spacing.LG, pady=Spacing.XS, anchor="w")

        self._conf_label = ctk.CTkLabel(
            self._scroll,
            text="50%",
            font=Fonts.MONO_SMALL,
            text_color=Colors.TEXT_MUTED,
        )
        self._conf_label.pack(padx=Spacing.LG, anchor="w")

        ctk.CTkLabel(
            self._scroll,
            text="Anonymization Method",
            font=Fonts.TINY,
            text_color=Colors.TEXT_SECONDARY,
        ).pack(padx=Spacing.LG, pady=(Spacing.SM, 0), anchor="w")

        self.var_anon_method = ctk.StringVar(value=AnonymizeMethod.GAUSSIAN_BLUR.value)
        methods = [m.value for m in AnonymizeMethod]

        self._method_menu = ctk.CTkOptionMenu(
            self._scroll,
            values=methods,
            variable=self.var_anon_method,
            fg_color=Colors.BG_DARK,
            button_color=Colors.BG_HOVER,
            button_hover_color=Colors.BORDER,
            dropdown_fg_color=Colors.BG_CARD,
            dropdown_hover_color=Colors.BG_HOVER,
            dropdown_text_color=Colors.TEXT_PRIMARY,
            text_color=Colors.TEXT_PRIMARY,
            font=Fonts.SMALL,
            width=200,
        )
        self._method_menu.pack(padx=Spacing.LG, pady=Spacing.XS, anchor="w")

        ctk.CTkLabel(
            self._scroll,
            text="Effect Intensity",
            font=Fonts.TINY,
            text_color=Colors.TEXT_SECONDARY,
        ).pack(padx=Spacing.LG, pady=(Spacing.SM, 0), anchor="w")

        self.var_intensity = ctk.IntVar(value=51)
        self._intensity_slider = ctk.CTkSlider(
            self._scroll,
            from_=5, to=101,
            variable=self.var_intensity,
            fg_color=Colors.BG_DARK,
            progress_color=Colors.ACCENT_PURPLE,
            button_color=Colors.TEXT_PRIMARY,
            button_hover_color=Colors.ACCENT_PURPLE,
            width=200,
        )
        self._intensity_slider.pack(padx=Spacing.LG, pady=Spacing.XS, anchor="w")

        self._btn_detect = ctk.CTkButton(
            self._scroll,
            text="🔍 Detect Faces Now",
            font=Fonts.SMALL,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.ACCENT_PRIMARY,
            height=30,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('detect_faces'),
        )
        self._btn_detect.pack(padx=Spacing.LG, pady=Spacing.SM, anchor="w")

    def _on_confidence_change(self, value):
        """Update confidence label."""
        self._conf_label.configure(text=f"{int(value * 100)}%")


    def _add_text_section(self):
        self._add_section_header("📝 TEXT REDACTION (Optional)")

        self.var_text_redact = ctk.BooleanVar(value=False)
        self._add_toggle("Enable Text Detection", self.var_text_redact)

        ctk.CTkLabel(
            self._scroll,
            text="Detects and blurs visible text\n(names, addresses, plates, etc.)",
            font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
            justify="left",
        ).pack(padx=Spacing.LG, anchor="w")

        self._btn_detect_text = ctk.CTkButton(
            self._scroll,
            text="🔍 Detect Text",
            font=Fonts.SMALL,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.ACCENT_ORANGE,
            height=30,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('detect_text'),
        )
        self._btn_detect_text.pack(padx=Spacing.LG, pady=Spacing.SM, anchor="w")


    def _add_analysis_section(self):
        self._add_section_header("🔬 ANALYSIS TOOLS")

        btn_frame = ctk.CTkFrame(self._scroll, fg_color="transparent")
        btn_frame.pack(fill="x", padx=Spacing.LG, pady=Spacing.XS)

        # Stego scan
        self._btn_stego = ctk.CTkButton(
            btn_frame,
            text="🕵️ Stego Scan",
            font=Fonts.SMALL,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.ACCENT_PURPLE,
            height=30,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('stego_scan'),
        )
        self._btn_stego.pack(fill="x", pady=(0, Spacing.XS))

        self._btn_watermark = ctk.CTkButton(
            btn_frame,
            text="💧 Watermark Check",
            font=Fonts.SMALL,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.ACCENT_YELLOW,
            height=30,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('watermark_scan'),
        )
        self._btn_watermark.pack(fill="x", pady=(0, Spacing.XS))

        self._btn_hash = ctk.CTkButton(
            btn_frame,
            text="#️⃣ Generate Hashes",
            font=Fonts.SMALL,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.ACCENT_GREEN,
            height=30,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('generate_hash'),
        )
        self._btn_hash.pack(fill="x")


    def _add_stego_sanitize_section(self):
        self._add_section_header("🧹 STEGANOGRAPHY SANITIZE")

        self.var_stego_sanitize = ctk.BooleanVar(value=False)
        self._add_toggle("Scrub LSB Data (Noise)", self.var_stego_sanitize)

        ctk.CTkLabel(
            self._scroll,
            text="Overwrites hidden pixel data with\nrandom noise, destroying any\nsteganographic payloads.",
            font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
            justify="left",
        ).pack(padx=Spacing.LG, anchor="w")


    def _add_injection_section(self):
        self._add_section_header("✏️ INJECT CUSTOM METADATA")

        self.var_inject_enabled = ctk.BooleanVar(value=False)
        self._add_toggle("Enable Custom Metadata", self.var_inject_enabled)

        self._injection_fields = {}
        fields = [
            ("Make", "Camera Make"),
            ("Model", "Camera Model"),
            ("Software", "Software"),
            ("Artist", "Artist"),
            ("Copyright", "Copyright"),
            ("DateTime", "Date (YYYY:MM:DD HH:MM:SS)"),
        ]

        for field_key, placeholder in fields:
            self._injection_fields[field_key] = ctk.CTkEntry(
                self._scroll,
                placeholder_text=placeholder,
                font=Fonts.SMALL,
                fg_color=Colors.BG_INPUT,
                border_color=Colors.BORDER,
                text_color=Colors.TEXT_PRIMARY,
                placeholder_text_color=Colors.TEXT_MUTED,
                height=28,
                corner_radius=4,
            )
            self._injection_fields[field_key].pack(
                fill="x", padx=Spacing.LG, pady=(Spacing.XS, 0)
            )

    def get_injection_data(self) -> dict:
        data = {}
        for key, entry in self._injection_fields.items():
            value = entry.get().strip()
            if value:
                data[key] = value
        return data


    def _add_export_section(self):
        export_frame = ctk.CTkFrame(self, fg_color=Colors.BG_ELEVATED, corner_radius=0)
        export_frame.pack(fill="x", side="bottom", padx=0, pady=0)

        self._btn_process = ctk.CTkButton(
            export_frame,
            text="⚡ Process & Preview",
            font=Fonts.BODY_BOLD,
            fg_color=Colors.ACCENT_PRIMARY,
            hover_color="#4090e0",
            text_color=Colors.TEXT_ON_ACCENT,
            height=40,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('process'),
        )
        self._btn_process.pack(fill="x", padx=Spacing.LG, pady=(Spacing.SM, Spacing.XS))

        self._btn_save = ctk.CTkButton(
            export_frame,
            text="💾 Save Cleaned Image",
            font=Fonts.BODY_BOLD,
            fg_color="#238636",
            hover_color="#2ea043",
            text_color=Colors.TEXT_ON_ACCENT,
            height=40,
            corner_radius=Sizing.CORNER_RADIUS,
            command=lambda: self._invoke('save'),
        )
        self._btn_save.pack(fill="x", padx=Spacing.LG, pady=(0, Spacing.LG))


    def _add_section_header(self, text: str):
        ctk.CTkLabel(
            self._scroll,
            text=text,
            font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_SECONDARY,
        ).pack(padx=Spacing.LG, pady=(Spacing.MD, Spacing.XS), anchor="w")

    def _add_toggle(self, text: str, variable: ctk.BooleanVar, command=None) -> ctk.CTkSwitch:
        switch = ctk.CTkSwitch(
            self._scroll,
            text=text,
            variable=variable,
            font=Fonts.SMALL,
            text_color=Colors.TEXT_PRIMARY,
            fg_color=Colors.BG_DARK,
            progress_color=Colors.ACCENT_GREEN,
            button_color=Colors.TEXT_SECONDARY,
            button_hover_color=Colors.TEXT_PRIMARY,
            command=command,
        )
        switch.pack(padx=Spacing.LG, pady=Spacing.XS, anchor="w")
        return switch

    def _add_divider(self):
        ctk.CTkFrame(
            self._scroll,
            fg_color=Colors.BORDER_SUBTLE,
            height=1,
        ).pack(fill="x", padx=Spacing.LG, pady=Spacing.SM)

    def _invoke(self, callback_name: str):
        if callback_name in self._callbacks:
            self._callbacks[callback_name]()

    def set_file_label(self, text: str):
        self._file_label.configure(text=text, text_color=Colors.TEXT_PRIMARY)

    def set_processing_state(self, is_processing: bool):
        state = "disabled" if is_processing else "normal"
        self._btn_process.configure(state=state)
        self._btn_save.configure(state=state)
        self._btn_open.configure(state=state)

        if is_processing:
            self._btn_process.configure(text="⏳ Processing...")
        else:
            self._btn_process.configure(text="⚡ Process & Preview")
