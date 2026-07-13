"""
Metadata Viewer — Scrollable categorized metadata display panel.
Shows EXIF, GPS, camera info, and other metadata in a collapsible tree view.
Highlights sensitive data (GPS, serial numbers) with warning colors.
"""

import customtkinter as ctk
from typing import Optional

from gui.theme import Colors, Fonts, Spacing, Sizing
from core.metadata import ImageMetadata, SENSITIVE_TAGS, CATEGORY_GPS


class MetadataViewer(ctk.CTkFrame):
    """
    Right-panel metadata viewer with categorized, color-coded tag display.
    Sensitive tags (GPS, serial numbers) are highlighted in red/yellow.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            fg_color=Colors.BG_CARD,
            corner_radius=0,
            **kwargs,
        )

        self._build_ui()
        self._current_metadata: Optional[ImageMetadata] = None

    def _build_ui(self):
        """Build the metadata viewer UI."""
        # Header
        header_frame = ctk.CTkFrame(self, fg_color=Colors.BG_ELEVATED, corner_radius=0, height=48)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)

        ctk.CTkLabel(
            header_frame,
            text="🔍 Metadata Inspector",
            font=Fonts.SUBHEADER,
            text_color=Colors.TEXT_PRIMARY,
        ).pack(side="left", padx=Spacing.LG, pady=Spacing.SM)

        self._tag_count_label = ctk.CTkLabel(
            header_frame,
            text="",
            font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
        )
        self._tag_count_label.pack(side="right", padx=Spacing.LG)

        # Scrollable content area
        self._scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=Colors.BG_CARD,
            scrollbar_button_color=Colors.SCROLLBAR_FG,
            scrollbar_button_hover_color=Colors.ACCENT_PRIMARY,
        )
        self._scroll_frame.pack(fill="both", expand=True, padx=0, pady=0)

        # Empty state
        self._empty_label = ctk.CTkLabel(
            self._scroll_frame,
            text="📂 Open an image to\nview its metadata",
            font=Fonts.BODY,
            text_color=Colors.TEXT_MUTED,
            justify="center",
        )
        self._empty_label.pack(expand=True, pady=80)

    def display_metadata(self, metadata: ImageMetadata):
        """
        Display parsed metadata in the viewer.

        Args:
            metadata: ImageMetadata object with categorized tags.
        """
        self._current_metadata = metadata

        # Clear existing content
        for widget in self._scroll_frame.winfo_children():
            widget.destroy()

        # Update tag count
        total = metadata.total_tags
        sensitive = len(metadata.sensitive_tags_found)
        count_text = f"{total} tags"
        if sensitive > 0:
            count_text += f" • ⚠️ {sensitive} sensitive"
        self._tag_count_label.configure(text=count_text)

        if total == 0:
            ctk.CTkLabel(
                self._scroll_frame,
                text="✅ No metadata found\nThis image is clean!",
                font=Fonts.BODY,
                text_color=Colors.ACCENT_GREEN,
                justify="center",
            ).pack(expand=True, pady=80)
            return

        # Display each category
        for cat_name, category in metadata.categories.items():
            if not category.tags:
                continue

            self._add_category_section(cat_name, category)

        # GPS coordinates link
        if metadata.has_gps and metadata.gps_coordinates:
            self._add_gps_section(metadata.gps_coordinates)

    def _add_category_section(self, cat_name: str, category):
        """Add a category section with its tags."""
        is_sensitive = category.is_sensitive

        # Category header
        header_color = Colors.ACCENT_RED if is_sensitive else Colors.ACCENT_PRIMARY
        header_frame = ctk.CTkFrame(
            self._scroll_frame,
            fg_color=Colors.BG_ELEVATED,
            corner_radius=Sizing.CORNER_RADIUS,
        )
        header_frame.pack(fill="x", padx=Spacing.SM, pady=(Spacing.MD, Spacing.XS))

        ctk.CTkLabel(
            header_frame,
            text=cat_name,
            font=Fonts.BODY_BOLD,
            text_color=header_color,
        ).pack(side="left", padx=Spacing.MD, pady=Spacing.SM)

        ctk.CTkLabel(
            header_frame,
            text=f"({len(category.tags)})",
            font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
        ).pack(side="right", padx=Spacing.MD)

        # Tags
        for tag_name, tag_value in category.tags.items():
            self._add_tag_row(tag_name, str(tag_value), tag_name in SENSITIVE_TAGS)

    def _add_tag_row(self, name: str, value: str, is_sensitive: bool = False):
        """Add a single tag name-value row."""
        row_frame = ctk.CTkFrame(
            self._scroll_frame,
            fg_color="transparent",
            height=28,
        )
        row_frame.pack(fill="x", padx=Spacing.LG)
        row_frame.pack_propagate(False)

        # Sensitive indicator
        name_color = Colors.ACCENT_RED if is_sensitive else Colors.TEXT_SECONDARY
        value_color = Colors.ACCENT_YELLOW if is_sensitive else Colors.TEXT_PRIMARY

        # Tag name
        ctk.CTkLabel(
            row_frame,
            text=f"{'⚠️ ' if is_sensitive else ''}{name}:",
            font=Fonts.SMALL,
            text_color=name_color,
            anchor="w",
            width=140,
        ).pack(side="left")

        # Tag value (truncated if too long)
        display_value = value if len(value) <= 60 else value[:57] + "..."
        ctk.CTkLabel(
            row_frame,
            text=display_value,
            font=Fonts.MONO_SMALL,
            text_color=value_color,
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

    def _add_gps_section(self, coordinates):
        """Add GPS coordinates section with map link."""
        lat, lon = coordinates

        gps_frame = ctk.CTkFrame(
            self._scroll_frame,
            fg_color=Colors.BG_ELEVATED,
            corner_radius=Sizing.CORNER_RADIUS,
            border_width=1,
            border_color=Colors.ACCENT_RED,
        )
        gps_frame.pack(fill="x", padx=Spacing.SM, pady=Spacing.MD)

        ctk.CTkLabel(
            gps_frame,
            text=f"⚠️ GPS Location Found",
            font=Fonts.BODY_BOLD,
            text_color=Colors.ACCENT_RED,
        ).pack(padx=Spacing.MD, pady=(Spacing.SM, 0))

        ctk.CTkLabel(
            gps_frame,
            text=f"Lat: {lat:.6f}  |  Lon: {lon:.6f}",
            font=Fonts.MONO,
            text_color=Colors.TEXT_PRIMARY,
        ).pack(padx=Spacing.MD, pady=Spacing.XS)

        ctk.CTkLabel(
            gps_frame,
            text="This image contains your exact location!\nRemove GPS data before sharing.",
            font=Fonts.TINY,
            text_color=Colors.ACCENT_YELLOW,
            justify="center",
        ).pack(padx=Spacing.MD, pady=(0, Spacing.SM))

    def clear(self):
        """Clear the metadata display."""
        self._current_metadata = None
        self._tag_count_label.configure(text="")

        for widget in self._scroll_frame.winfo_children():
            widget.destroy()

        self._empty_label = ctk.CTkLabel(
            self._scroll_frame,
            text="📂 Open an image to\nview its metadata",
            font=Fonts.BODY,
            text_color=Colors.TEXT_MUTED,
            justify="center",
        )
        self._empty_label.pack(expand=True, pady=80)
