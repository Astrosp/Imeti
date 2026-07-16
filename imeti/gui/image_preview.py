import cv2
import numpy as np
import customtkinter as ctk
from PIL import Image
from typing import Optional, List

from imeti.gui.theme import Colors, Fonts, Spacing, Sizing
from imeti.core.face_detector import FaceRegion


class ImagePreview(ctk.CTkFrame):

    def __init__(self, parent, height=None, **kwargs):
        super().__init__(
            parent,
            fg_color=Colors.BG_DARK,
            corner_radius=0,
            height=height or 450,
            **kwargs,
        )
        if height:
            self.pack_propagate(False)

        self._original_image: Optional[Image.Image] = None
        self._processed_image: Optional[Image.Image] = None
        self._faces: List[FaceRegion] = []
        self._original_tk: Optional[ctk.CTkImage] = None
        self._processed_tk: Optional[ctk.CTkImage] = None

        self._build_ui()

    def _build_ui(self):
        # Main display area (Tabview)
        self._canvas_frame = ctk.CTkFrame(self, fg_color=Colors.BG_DARK)
        self._canvas_frame.pack(fill="both", expand=True, padx=Spacing.XS, pady=Spacing.XS)

        self._tabview = ctk.CTkTabview(
            self._canvas_frame,
            fg_color=Colors.BG_CARD,
            segmented_button_fg_color=Colors.BG_ELEVATED,
            segmented_button_selected_color=Colors.BG_HOVER,
            segmented_button_unselected_color=Colors.BG_ELEVATED,
            text_color=Colors.TEXT_PRIMARY,
        )
        self._tabview.pack(fill="both", expand=True)

        self._tabview.add("Original")
        self._tabview.add("Processed")

        self._left_label = ctk.CTkLabel(
            self._tabview.tab("Original"),
            text="📂 Drop or open an image\nto get started",
            font=Fonts.BODY,
            text_color=Colors.TEXT_MUTED,
            image=None,
        )
        self._left_label.pack(expand=True, fill="both")

        self._right_label = ctk.CTkLabel(
            self._tabview.tab("Processed"),
            text="Processed preview\nwill appear here",
            font=Fonts.BODY,
            text_color=Colors.TEXT_MUTED,
            image=None,
        )
        self._right_label.pack(expand=True, fill="both")

        self._canvas_frame.bind("<Configure>", self._on_resize)

    def set_original(self, image: Image.Image, file_info: str = ""):
        self._original_image = image.copy()
        self._update_displays()

    def set_processed(self, image: Image.Image):
        self._processed_image = image.copy()
        self._update_displays()
        try:
            self._tabview.set("Processed")
        except Exception:
            pass

    def set_faces(self, faces: List[FaceRegion]):
        self._faces = faces
        self._update_displays()

    def _update_displays(self):
        try:
            frame_w = self._canvas_frame.winfo_width()
            frame_h = self._canvas_frame.winfo_height()
        except Exception:
            frame_w = 800
            frame_h = 500

        max_w = max(100, frame_w - Spacing.MD)
        max_h = max(100, frame_h - 40 - Spacing.MD)

        if self._original_image:
            display_img = self._original_image.copy()
            if self._faces:
                display_img = self._draw_faces_on_pil(display_img, self._faces)
            display_img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
            self._original_tk = ctk.CTkImage(
                light_image=display_img, dark_image=display_img, size=display_img.size
            )
            self._left_label.configure(image=self._original_tk, text="")

        if self._processed_image:
            display_img = self._processed_image.copy()
            display_img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
            self._processed_tk = ctk.CTkImage(
                light_image=display_img, dark_image=display_img, size=display_img.size
            )
            self._right_label.configure(image=self._processed_tk, text="")

    def _draw_faces_on_pil(self, pil_image: Image.Image, faces: List[FaceRegion]) -> Image.Image:
        cv_img = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

        for face in faces:
            cv2.rectangle(
                cv_img,
                (face.x, face.y),
                (face.x + face.w, face.y + face.h),
                (0, 255, 100), 2,
            )

            label = f"{face.confidence:.0%}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
            cv2.rectangle(
                cv_img,
                (face.x, face.y - label_size[1] - 8),
                (face.x + label_size[0] + 6, face.y),
                (0, 255, 100), -1,
            )
            cv2.putText(
                cv_img, label,
                (face.x + 3, face.y - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1,
            )

        return Image.fromarray(cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB))

    def _on_resize(self, event):
        if self._original_image or self._processed_image:
            self.after(100, self._update_displays)

    def clear(self):
        self._original_image = None
        self._processed_image = None
        self._faces = []
        self._original_tk = None
        self._processed_tk = None

        self._left_label.configure(
            image=None, text="📂 Drop or open an image\nto get started",
        )
        self._right_label.configure(
            image=None, text="Processed preview\nwill appear here",
        )