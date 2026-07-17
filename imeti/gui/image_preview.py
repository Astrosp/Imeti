import cv2
import numpy as np
import customtkinter as ctk
from PIL import Image, ImageTk
from typing import Optional, List
from tkinter import Canvas

from imeti.gui.theme import Colors, Fonts, Spacing, Sizing
from imeti.core.face_detector import FaceRegion


class ImagePreview(ctk.CTkFrame):

    ZOOM_STEP = 1.2      # 20 % per scroll tick
    MIN_ZOOM = 0.1
    MAX_ZOOM = 10.0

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

        # Zoom / pan state
        self._zoom_level: float = 1.0   # 1.0 = fit-to-view
        self._fit_scale: float = 1.0
        self._pan_x: float = 0.0
        self._pan_y: float = 0.0
        self._drag_start_x: int = 0
        self._drag_start_y: int = 0
        self._is_fit: bool = True

        self._build_ui()

    def _build_ui(self):
        self._canvas_frame = ctk.CTkFrame(self, fg_color=Colors.BG_DARK)
        self._canvas_frame.pack(fill="both", expand=True, padx=Spacing.XS, pady=Spacing.XS)

        zoom_bar = ctk.CTkFrame(self._canvas_frame, fg_color=Colors.BG_ELEVATED, height=28)
        zoom_bar.pack(fill="x", side="bottom")
        zoom_bar.pack_propagate(False)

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

        orig_tab = self._tabview.tab("Original")
        self._orig_canvas = Canvas(
            orig_tab, bg=Colors.BG_CARD, highlightthickness=0,
        )
        self._orig_canvas.pack(fill="both", expand=True)
        self._orig_canvas_img_id = None
        self._orig_tk_img = None

        proc_tab = self._tabview.tab("Processed")
        self._proc_canvas = Canvas(
            proc_tab, bg=Colors.BG_CARD, highlightthickness=0,
        )
        self._proc_canvas.pack(fill="both", expand=True)
        self._proc_canvas_img_id = None
        self._proc_tk_img = None

        self._orig_canvas.bind("<Configure>", self._on_orig_configure)
        self._proc_canvas.bind("<Configure>", self._on_proc_configure)

        self._orig_canvas.bind("<MouseWheel>", self._on_scroll)
        self._proc_canvas.bind("<MouseWheel>", self._on_scroll)
        self._orig_canvas.bind("<Button-4>", lambda e: self._on_scroll_linux(e, 1))
        self._orig_canvas.bind("<Button-5>", lambda e: self._on_scroll_linux(e, -1))
        self._proc_canvas.bind("<Button-4>", lambda e: self._on_scroll_linux(e, 1))
        self._proc_canvas.bind("<Button-5>", lambda e: self._on_scroll_linux(e, -1))

        for canvas in (self._orig_canvas, self._proc_canvas):
            canvas.bind("<ButtonPress-1>", self._on_drag_start)
            canvas.bind("<B1-Motion>", self._on_drag_move)



        ctk.CTkButton(
            zoom_bar, text="Fit", font=Fonts.TINY, width=40, height=22,
            fg_color=Colors.BG_HOVER, hover_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY, corner_radius=4,
            command=self._zoom_fit,
        ).pack(side="left", padx=(Spacing.SM, 2), pady=2)

        ctk.CTkButton(
            zoom_bar, text="−", font=Fonts.BODY_BOLD, width=28, height=22,
            fg_color=Colors.BG_HOVER, hover_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY, corner_radius=4,
            command=self._zoom_out,
        ).pack(side="left", padx=2, pady=2)

        self._zoom_label = ctk.CTkLabel(
            zoom_bar, text="Fit", font=Fonts.MONO_SMALL,
            text_color=Colors.TEXT_MUTED, width=56,
        )
        self._zoom_label.pack(side="left", padx=2)

        ctk.CTkButton(
            zoom_bar, text="+", font=Fonts.BODY_BOLD, width=28, height=22,
            fg_color=Colors.BG_HOVER, hover_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY, corner_radius=4,
            command=self._zoom_in,
        ).pack(side="left", padx=2, pady=2)

        ctk.CTkButton(
            zoom_bar, text="1:1", font=Fonts.TINY, width=36, height=22,
            fg_color=Colors.BG_HOVER, hover_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY, corner_radius=4,
            command=self._zoom_actual,
        ).pack(side="left", padx=2, pady=2)

        # Draw placeholder on start
        self.after(100, self._draw_placeholder)



    def set_original(self, image: Image.Image, file_info: str = ""):
        self._original_image = image.copy()
        self._reset_view()
        self._render_all()

    def set_processed(self, image: Image.Image):
        self._processed_image = image.copy()
        self._render_all()
        try:
            self._tabview.set("Processed")
        except Exception:
            pass

    def set_faces(self, faces: List[FaceRegion]):
        self._faces = faces
        self._render_all()

    def clear(self):
        self._original_image = None
        self._processed_image = None
        self._faces = []
        self._orig_tk_img = None
        self._proc_tk_img = None
        self._orig_canvas.delete("all")
        self._proc_canvas.delete("all")
        self._reset_view()
        self._draw_placeholder()



    def _reset_view(self):
        self._zoom_level = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._is_fit = True
        self._zoom_label.configure(text="Fit")

    def _compute_fit_scale(self, canvas, image):
        cw = max(canvas.winfo_width(), 100)
        ch = max(canvas.winfo_height(), 100)
        iw, ih = image.size
        if iw == 0 or ih == 0:
            return 1.0
        return min(cw / iw, ch / ih)

    def _effective_scale(self, canvas, image):
        fit = self._compute_fit_scale(canvas, image)
        if self._is_fit:
            return fit
        return self._zoom_level

    def _zoom_fit(self):
        self._is_fit = True
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._zoom_label.configure(text="Fit")
        self._render_all()

    def _zoom_actual(self):
        self._is_fit = False
        self._zoom_level = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._zoom_label.configure(text="100%")
        self._render_all()

    def _zoom_in(self):
        self._apply_zoom(self.ZOOM_STEP)

    def _zoom_out(self):
        self._apply_zoom(1.0 / self.ZOOM_STEP)

    def _apply_zoom(self, factor, center_x=None, center_y=None):
        img = self._get_active_image()
        if img is None:
            return

        canvas = self._get_active_canvas()
        old_scale = self._effective_scale(canvas, img)

        self._is_fit = False
        new_zoom = old_scale * factor
        new_zoom = max(self.MIN_ZOOM, min(self.MAX_ZOOM, new_zoom))
        self._zoom_level = new_zoom

        if center_x is not None and center_y is not None:
            self._pan_x = center_x - (center_x - self._pan_x) * (new_zoom / old_scale)
            self._pan_y = center_y - (center_y - self._pan_y) * (new_zoom / old_scale)

        pct = int(new_zoom * 100)
        self._zoom_label.configure(text=f"{pct}%")
        self._render_all()

    def _on_scroll(self, event):
        if event.delta > 0:
            self._apply_zoom(self.ZOOM_STEP, event.x, event.y)
        elif event.delta < 0:
            self._apply_zoom(1.0 / self.ZOOM_STEP, event.x, event.y)

    def _on_scroll_linux(self, event, direction):
        if direction > 0:
            self._apply_zoom(self.ZOOM_STEP, event.x, event.y)
        else:
            self._apply_zoom(1.0 / self.ZOOM_STEP, event.x, event.y)

    def _on_drag_start(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def _on_drag_move(self, event):
        if self._get_active_image() is None:
            return
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self._pan_x += dx
        self._pan_y += dy
        self._render_all()



    def _get_active_canvas(self):
        try:
            tab_name = self._tabview.get()
        except Exception:
            tab_name = "Original"
        return self._orig_canvas if tab_name == "Original" else self._proc_canvas

    def _get_active_image(self):
        try:
            tab_name = self._tabview.get()
        except Exception:
            tab_name = "Original"
        if tab_name == "Processed":
            return self._processed_image
        return self._original_image

    def _render_all(self):
        self._render_canvas(
            self._orig_canvas, self._original_image,
            draw_faces=True,
        )
        self._render_canvas(
            self._proc_canvas, self._processed_image,
            draw_faces=False,
        )

    def _render_canvas(self, canvas, image, draw_faces=False):
        canvas.delete("all")

        if image is None:
            return

        scale = self._effective_scale(canvas, image)
        iw, ih = image.size
        display_w = max(1, int(iw * scale))
        display_h = max(1, int(ih * scale))

        display_img = image.copy()

        if draw_faces and self._faces:
            display_img = self._draw_faces_on_pil(display_img, self._faces)

        display_img = display_img.resize(
            (display_w, display_h), Image.Resampling.LANCZOS
        )

        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        cx = (cw - display_w) / 2 + self._pan_x
        cy = (ch - display_h) / 2 + self._pan_y

        tk_img = ImageTk.PhotoImage(display_img)

        canvas.create_image(cx, cy, anchor="nw", image=tk_img)

        if canvas is self._orig_canvas:
            self._orig_tk_img = tk_img
        else:
            self._proc_tk_img = tk_img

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



    def _on_orig_configure(self, event):
        if self._original_image:
            self.after(50, self._render_all)
        else:
            self.after(50, self._draw_placeholder)

    def _on_proc_configure(self, event):
        if self._processed_image:
            self.after(50, self._render_all)

    def _draw_placeholder(self):
        if self._original_image is not None:
            return
        self._orig_canvas.delete("all")
        cw = max(self._orig_canvas.winfo_width(), 200)
        ch = max(self._orig_canvas.winfo_height(), 200)
        self._orig_canvas.create_text(
            cw // 2, ch // 2,
            text="📂 Drop or open an image to get started",
            fill=Colors.TEXT_MUTED, font=("Segoe UI", 13),
        )
