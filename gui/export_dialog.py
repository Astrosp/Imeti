"""
Export Dialog — Modal dialog for export settings.
Allows user to configure output format, quality, and destination.
"""

import os
import customtkinter as ctk
from typing import Optional, Callable
from PIL import Image

from gui.theme import Colors, Fonts, Spacing, Sizing
from core.export import ExportEngine, EXPORT_FORMATS, FORMAT_EXTENSIONS


class ExportDialog(ctk.CTkToplevel):
    """
    Modal export settings dialog.
    Shows format selection, quality slider, output path, and file size estimate.
    """

    def __init__(
        self,
        parent,
        image: Image.Image,
        original_path: str,
        on_export: Callable,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)

        self._image = image
        self._original_path = original_path
        self._on_export = on_export
        self._result = None

        # Window setup
        self.title("Export Settings")
        self.geometry("500x520")
        self.resizable(False, False)
        self.configure(fg_color=Colors.BG_ELEVATED)

        # Make modal
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self._update_estimate()

        # Center on parent
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 500) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 520) // 2
        self.geometry(f"+{x}+{y}")

    def _build_ui(self):
        """Build the export dialog UI."""
        # Header
        header = ctk.CTkFrame(self, fg_color=Colors.BG_CARD, corner_radius=0, height=56)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="💾 Export Settings",
            font=Fonts.HEADER,
            text_color=Colors.TEXT_PRIMARY,
        ).pack(side="left", padx=Spacing.XL, pady=Spacing.MD)

        # Content
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=Spacing.XL, pady=Spacing.LG)

        # Output Format
        ctk.CTkLabel(
            content,
            text="Output Format",
            font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY,
        ).pack(anchor="w", pady=(0, Spacing.XS))

        self.var_format = ctk.StringVar(value="Same as Original")
        self._format_menu = ctk.CTkOptionMenu(
            content,
            values=list(EXPORT_FORMATS.keys()),
            variable=self.var_format,
            fg_color=Colors.BG_DARK,
            button_color=Colors.BG_HOVER,
            button_hover_color=Colors.BORDER,
            dropdown_fg_color=Colors.BG_CARD,
            dropdown_hover_color=Colors.BG_HOVER,
            dropdown_text_color=Colors.TEXT_PRIMARY,
            text_color=Colors.TEXT_PRIMARY,
            font=Fonts.BODY,
            width=300,
            command=self._on_format_change,
        )
        self._format_menu.pack(anchor="w", pady=(0, Spacing.LG))

        # Quality Slider
        ctk.CTkLabel(
            content,
            text="Quality",
            font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY,
        ).pack(anchor="w", pady=(0, Spacing.XS))

        quality_frame = ctk.CTkFrame(content, fg_color="transparent")
        quality_frame.pack(fill="x", pady=(0, Spacing.LG))

        self.var_quality = ctk.IntVar(value=95)
        self._quality_slider = ctk.CTkSlider(
            quality_frame,
            from_=10, to=100,
            variable=self.var_quality,
            fg_color=Colors.BG_DARK,
            progress_color=Colors.ACCENT_PRIMARY,
            button_color=Colors.TEXT_PRIMARY,
            button_hover_color=Colors.ACCENT_PRIMARY,
            width=300,
            command=self._on_quality_change,
        )
        self._quality_slider.pack(side="left")

        self._quality_label = ctk.CTkLabel(
            quality_frame,
            text="95%",
            font=Fonts.MONO,
            text_color=Colors.TEXT_PRIMARY,
            width=50,
        )
        self._quality_label.pack(side="left", padx=Spacing.SM)

        # Strip metadata toggle
        self.var_strip = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(
            content,
            text="Strip all metadata from output",
            variable=self.var_strip,
            font=Fonts.BODY,
            text_color=Colors.TEXT_PRIMARY,
            fg_color=Colors.BG_DARK,
            progress_color=Colors.ACCENT_GREEN,
            button_color=Colors.TEXT_SECONDARY,
            button_hover_color=Colors.TEXT_PRIMARY,
        ).pack(anchor="w", pady=(0, Spacing.LG))

        # File size estimate
        estimate_frame = ctk.CTkFrame(
            content,
            fg_color=Colors.BG_CARD,
            corner_radius=Sizing.CORNER_RADIUS,
        )
        estimate_frame.pack(fill="x", pady=(0, Spacing.LG))

        ctk.CTkLabel(
            estimate_frame,
            text="📊 Estimated Output",
            font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_SECONDARY,
        ).pack(anchor="w", padx=Spacing.MD, pady=(Spacing.SM, 0))

        self._estimate_label = ctk.CTkLabel(
            estimate_frame,
            text="Calculating...",
            font=Fonts.MONO,
            text_color=Colors.TEXT_PRIMARY,
        )
        self._estimate_label.pack(anchor="w", padx=Spacing.MD, pady=(0, Spacing.SM))

        # Image info
        info_text = (
            f"Original: {self._image.width}×{self._image.height} | "
            f"{self._image.mode}"
        )
        ctk.CTkLabel(
            content,
            text=info_text,
            font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
        ).pack(anchor="w", pady=(0, Spacing.LG))

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=Spacing.XL, pady=(0, Spacing.LG))

        ctk.CTkButton(
            btn_frame,
            text="Cancel",
            font=Fonts.BODY,
            fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY,
            height=Sizing.BUTTON_HEIGHT,
            width=120,
            corner_radius=Sizing.CORNER_RADIUS,
            command=self.destroy,
        ).pack(side="right", padx=(Spacing.SM, 0))

        ctk.CTkButton(
            btn_frame,
            text="💾 Export",
            font=Fonts.BODY_BOLD,
            fg_color="#238636",
            hover_color="#2ea043",
            text_color=Colors.TEXT_ON_ACCENT,
            height=Sizing.BUTTON_HEIGHT,
            width=160,
            corner_radius=Sizing.CORNER_RADIUS,
            command=self._do_export,
        ).pack(side="right")

    def _on_format_change(self, value):
        """Update estimate when format changes."""
        self._update_estimate()

    def _on_quality_change(self, value):
        """Update quality label and estimate."""
        self._quality_label.configure(text=f"{int(value)}%")
        self._update_estimate()

    def _update_estimate(self):
        """Update the file size estimate."""
        try:
            fmt_display = self.var_format.get()
            fmt = EXPORT_FORMATS.get(fmt_display)

            if fmt is None:
                # Same as original
                ext = os.path.splitext(self._original_path)[1].lower()
                from core.image_loader import SUPPORTED_FORMATS
                fmt = SUPPORTED_FORMATS.get(ext, 'JPEG')

            estimated_size = ExportEngine.estimate_size(
                self._image, fmt, self.var_quality.get()
            )

            size_str = self._human_size(estimated_size)
            self._estimate_label.configure(
                text=f"~{size_str} | Format: {fmt} | Quality: {self.var_quality.get()}%"
            )
        except Exception:
            self._estimate_label.configure(text="Unable to estimate")

    def _do_export(self):
        """Trigger the export callback."""
        fmt_display = self.var_format.get()
        fmt = EXPORT_FORMATS.get(fmt_display)

        self._on_export(
            output_format=fmt,
            quality=self.var_quality.get(),
            strip_metadata=self.var_strip.get(),
        )
        self.destroy()

    @staticmethod
    def _human_size(size_bytes: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
