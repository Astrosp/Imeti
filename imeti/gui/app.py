import os
import threading
import cv2
import numpy as np
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image
from typing import Optional, List

from imeti.gui.theme import Colors, Fonts, Spacing, Sizing
from imeti.gui.toolbar import Toolbar
from imeti.gui.image_preview import ImagePreview
from imeti.gui.bottom_panel import BottomPanel
from imeti.gui.export_dialog import ExportDialog

from imeti.core.image_loader import ImageLoader, FILE_DIALOG_TYPES, ImageInfo
from imeti.core.metadata import MetadataReader, MetadataStripper, ImageMetadata
from imeti.core.face_detector import FaceRegion, get_face_detector
from imeti.core.face_anonymizer import FaceAnonymizer, AnonymizeMethod
from imeti.core.hash_generator import HashGenerator
from imeti.core.steganography import SteganographyScanner
from imeti.core.watermark import WatermarkDetector
from imeti.core.text_redactor import get_text_redactor
from imeti.core.export import ExportEngine, EXPORT_FORMATS, FORMAT_EXTENSIONS


class ImateApp(ctk.CTk):


    def __init__(self):
        super().__init__()

    
        self.title("Imeti — Image Privacy Tool")
        self.geometry(f"{Sizing.WINDOW_WIDTH}x{Sizing.WINDOW_HEIGHT}")
        self.minsize(Sizing.MIN_WIDTH, Sizing.MIN_HEIGHT)
        self.configure(fg_color=Colors.BG_DARK)

        try:
            from PIL import ImageTk
            icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "icon.png")
            if os.path.exists(icon_path):
                icon_img = ImageTk.PhotoImage(Image.open(icon_path))
                self.wm_iconphoto(False, icon_img)
        except Exception:
            pass

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._current_path: Optional[str] = None
        self._current_image: Optional[Image.Image] = None
        self._processed_image: Optional[Image.Image] = None
        self._metadata: Optional[ImageMetadata] = None
        self._detected_faces: List[FaceRegion] = []
        self._batch_paths: List[str] = []
        self._is_batch_mode: bool = False

        self._build_layout()

    def _build_layout(self):

        toolbar_callbacks = {
            'open_file': self._open_file,
            'open_folder': self._open_folder,
            'process': self._process_image,
            'save': self._save_image,
        }
        panel_callbacks = {
            'detect_faces': self._detect_faces,
            'detect_text': self._detect_text,
            'stego_scan': self._run_stego_scan,
            'watermark_scan': self._run_watermark_scan,
            'generate_hash': self._generate_hash,
        }

        self.toolbar = Toolbar(self, callbacks=toolbar_callbacks)
        self.toolbar.pack(fill="x", side="top")

        self._status_frame = ctk.CTkFrame(
            self, fg_color=Colors.BG_ELEVATED, corner_radius=0,
            height=Sizing.STATUS_BAR_HEIGHT,
        )
        self._status_frame.pack(fill="x", side="bottom")
        self._status_frame.pack_propagate(False)

        self._status_label = ctk.CTkLabel(
            self._status_frame, text="Ready — No image loaded",
            font=Fonts.TINY, text_color=Colors.TEXT_MUTED,
        )
        self._status_label.pack(side="left", padx=Spacing.LG)

        self._hash_label = ctk.CTkLabel(
            self._status_frame, text="",
            font=Fonts.MONO_SMALL, text_color=Colors.TEXT_MUTED,
        )
        self._hash_label.pack(side="right", padx=Spacing.LG)

        self.main_scroll = ctk.CTkScrollableFrame(
            self, fg_color=Colors.BG_DARK,
            scrollbar_button_color=Colors.SCROLLBAR_FG,
            scrollbar_button_hover_color=Colors.ACCENT_PRIMARY
        )
        self.main_scroll.pack(fill="both", expand=True)

        self.preview = ImagePreview(self.main_scroll, height=450)
        self.preview.pack(fill="x", padx=Spacing.LG, pady=Spacing.LG)
        self.preview.pack_propagate(False)

        self.panel = BottomPanel(self.main_scroll, callbacks=panel_callbacks, height=500)
        self.panel.pack(fill="x", padx=Spacing.LG, pady=(0, Spacing.LG))
        self.panel.pack_propagate(False)


    def _set_status(self, text: str, color: str = None):
        self._status_label.configure(
            text=text, text_color=color or Colors.TEXT_PRIMARY,
        )

    def _set_hash(self, hash_text: str):
        if hash_text:
            short = hash_text[:16] + "..."
            self._hash_label.configure(text=f"SHA-256: {short}")
        else:
            self._hash_label.configure(text="")


    def _open_file(self):
        path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=FILE_DIALOG_TYPES,
        )
        if path:
            self._load_image(path)

    def _open_folder(self):
        folder = filedialog.askdirectory(title="Select Folder for Batch Processing")
        if not folder:
            return

        images = ImageLoader.scan_directory(folder)
        if not images:
            messagebox.showinfo("No Images", "No supported images found in this folder.")
            return

        self._batch_paths = images
        self._is_batch_mode = True
        self.toolbar.set_file_label(f"📁 Batch: {len(images)} images in {os.path.basename(folder)}")

        self._load_image(images[0])
        self._set_status(
            f"Batch mode: {len(images)} images loaded — press Process to apply to all",
            Colors.ACCENT_YELLOW,
        )

    def _load_image(self, path: str):
        try:
            self._current_path = path
            self._current_image = ImageLoader.load(path)
            self._processed_image = None
            self._detected_faces = []

            info = ImageLoader.get_info(path)
            self.toolbar.set_file_label(
                f"📄 {info.filename}  •  {info.width}×{info.height}  •  {info.file_size_human}  •  {info.format}"
            )

            self.preview.set_original(self._current_image)

            self._metadata = MetadataReader.read_all(path)
            self.panel.display_metadata(self._metadata)

            self._set_status(
                f"📄 {info.filename} | {info.width}×{info.height} | {info.format} | {info.file_size_human}",
                Colors.TEXT_PRIMARY,
            )

            self._run_in_thread(self._compute_hash_bg, path)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image:\n{e}")

    def _compute_hash_bg(self, path: str):
        try:
            result = HashGenerator.compute(path, 'sha256')
            self.after(0, lambda: self._set_hash(result))
        except Exception:
            pass


    def _process_image(self):
        if self._current_image is None:
            messagebox.showwarning("No Image", "Please open an image first.")
            return

        if self._is_batch_mode and self._batch_paths:
            self._process_batch()
            return

        self.toolbar.set_processing_state(True)
        self._set_status("⏳ Processing...", Colors.ACCENT_YELLOW)

        self._run_in_thread(self._process_single)

    def _process_single(self):
        try:
            processed = self._current_image.copy()

            if self.panel.var_face_enabled.get():
                detector = get_face_detector()
                detector.ensure_model(
                    progress_callback=lambda msg: self.after(
                        0, lambda m=msg: self._set_status(m, Colors.ACCENT_YELLOW)
                    )
                )

                confidence = self.panel.var_confidence.get()
                self._detected_faces = detector.detect_from_pil(processed, confidence)

                if self._detected_faces:
                    method_name = self.panel.var_anon_method.get()
                    method = AnonymizeMethod(method_name)
                    intensity = self.panel.var_intensity.get()
                    if intensity % 2 == 0:
                        intensity += 1

                    processed = FaceAnonymizer.anonymize_pil(
                        processed, self._detected_faces, method, intensity
                    )

            if self.panel.var_text_redact.get():
                redactor = get_text_redactor()
                if redactor.ensure_model():
                    cv_img = cv2.cvtColor(np.array(processed), cv2.COLOR_RGB2BGR)
                    regions = redactor.detect_text(cv_img)
                    if regions:
                        cv_img = redactor.redact_text(cv_img, regions)
                        processed = Image.fromarray(cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB))

            # Steganography sanitizer — scramble LSB data
            if self.panel.var_stego_sanitize.get():
                self.after(0, lambda: self._set_status(
                    "🧹 Scrubbing steganographic data...", Colors.ACCENT_YELLOW
                ))
                processed = SteganographyScanner.sanitize(processed)

            self._processed_image = processed

            face_count = len(self._detected_faces)
            self.after(0, lambda: self._on_processing_complete(face_count))

        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda msg=err_msg: self._on_processing_error(msg))

    def _on_processing_complete(self, face_count: int):
        self.toolbar.set_processing_state(False)

        if self._processed_image:
            self.preview.set_processed(self._processed_image)

        if self._detected_faces:
            self.preview.set_faces(self._detected_faces)

        status = "✅ Processing complete"
        if face_count > 0:
            status += f" — {face_count} face{'s' if face_count > 1 else ''} anonymized"
        else:
            status += " — No faces detected"

        self._set_status(status, Colors.ACCENT_GREEN)

    def _on_processing_error(self, error: str):
        self.toolbar.set_processing_state(False)
        self._set_status(f"❌ Error: {error}", Colors.ACCENT_RED)
        messagebox.showerror("Processing Error", f"An error occurred:\n{error}")


    def _process_batch(self):
        output_dir = filedialog.askdirectory(title="Select Output Folder for Batch Results")
        if not output_dir:
            return

        self.toolbar.set_processing_state(True)
        self._set_status("⏳ Batch processing...", Colors.ACCENT_YELLOW)

        self._run_in_thread(self._batch_worker, output_dir)

    def _batch_worker(self, output_dir: str):
        total = len(self._batch_paths)
        results = {'success': 0, 'errors': 0}

        detector = None
        if self.panel.var_face_enabled.get():
            detector = get_face_detector()
            detector.ensure_model()

        for i, path in enumerate(self._batch_paths):
            try:
                self.after(0, lambda p=path, n=i+1: self._set_status(
                    f"⏳ Processing {n}/{total}: {os.path.basename(p)}",
                    Colors.ACCENT_YELLOW,
                ))

                img = ImageLoader.load(path)

                # Face anonymization
                if detector and self.panel.var_face_enabled.get():
                    confidence = self.panel.var_confidence.get()
                    faces = detector.detect_from_pil(img, confidence)
                    if faces:
                        method_name = self.panel.var_anon_method.get()
                        method = AnonymizeMethod(method_name)
                        intensity = self.panel.var_intensity.get()
                        if intensity % 2 == 0:
                            intensity += 1
                        img = FaceAnonymizer.anonymize_pil(img, faces, method, intensity)

                # Steganography sanitizer — scramble LSB data
                if self.panel.var_stego_sanitize.get():
                    img = SteganographyScanner.sanitize(img)

                filename = os.path.basename(path)
                base, ext = os.path.splitext(filename)
                output_path = os.path.join(output_dir, f"{base}_cleaned{ext}")

                # Export
                strip_all = self.panel.var_strip_all.get()
                if strip_all:
                    ExportEngine.export(img, output_path, quality=95, strip_metadata=True)
                else:
                    img.save(output_path)
                    if any([self.panel.var_strip_gps.get(),
                            self.panel.var_strip_camera.get(),
                            self.panel.var_strip_datetime.get()]):
                        MetadataStripper.strip_selective(
                            path, output_path,
                            remove_gps=self.panel.var_strip_gps.get(),
                            remove_camera=self.panel.var_strip_camera.get(),
                            remove_datetime=self.panel.var_strip_datetime.get(),
                            remove_thumbnail=self.panel.var_strip_thumbnail.get(),
                            remove_icc_profile=self.panel.var_strip_icc.get(),
                            remove_software=self.panel.var_strip_software.get(),
                        )

                results['success'] += 1

            except Exception:
                results['errors'] += 1

        self.after(0, lambda: self._on_batch_complete(results, total, output_dir))

    def _on_batch_complete(self, results: dict, total: int, output_dir: str):
        self.toolbar.set_processing_state(False)

        msg = f"✅ Batch complete: {results['success']}/{total} processed"
        if results['errors'] > 0:
            msg += f" ({results['errors']} errors)"

        self._set_status(msg, Colors.ACCENT_GREEN)
        messagebox.showinfo(
            f"Processed {results['success']}/{total} images.\n"
            f"Errors: {results['errors']}\n"
            f"Output: {output_dir}",
        )


    def _detect_faces(self):
        if self._current_image is None:
            messagebox.showwarning("No Image", "Please open an image first.")
            return

        self._set_status("🔍 Detecting faces...", Colors.ACCENT_YELLOW)

        def detect():
            try:
                detector = get_face_detector()
                detector.ensure_model(
                    progress_callback=lambda msg: self.after(
                        0, lambda m=msg: self._set_status(m, Colors.ACCENT_YELLOW)
                    )
                )
                confidence = self.panel.var_confidence.get()
                faces = detector.detect_from_pil(self._current_image, confidence)
                self._detected_faces = faces
                self.after(0, lambda: self._on_faces_detected(faces))
            except Exception as e:
                err_msg = str(e)
                self.after(0, lambda msg=err_msg: self._set_status(
                    f"❌ Face detection failed: {msg}", Colors.ACCENT_RED
                ))

        self._run_in_thread(detect)

    def _on_faces_detected(self, faces: List[FaceRegion]):
        self.preview.set_faces(faces)
        count = len(faces)
        if count > 0:
            confidences = ", ".join(f"{f.confidence:.0%}" for f in faces)
            self._set_status(
                f"👤 Found {count} face{'s' if count > 1 else ''} ({confidences})",
                Colors.ACCENT_GREEN,
            )
        else:
            self._set_status("No faces detected", Colors.TEXT_MUTED)


    def _detect_text(self):
        if self._current_image is None:
            messagebox.showwarning("No Image", "Please open an image first.")
            return

        self._set_status("📝 Detecting text regions...", Colors.ACCENT_YELLOW)

        def detect():
            try:
                redactor = get_text_redactor()
                if not redactor.ensure_model(
                    progress_callback=lambda msg: self.after(
                        0, lambda m=msg: self._set_status(m, Colors.ACCENT_YELLOW)
                    )
                ):
                    self.after(0, lambda: messagebox.showwarning(
                        "Model Not Available",
                        "Text detection model could not be downloaded.\n"
                        "Please check your internet connection.",
                    ))
                    return

                cv_img = cv2.cvtColor(np.array(self._current_image), cv2.COLOR_RGB2BGR)
                regions = redactor.detect_text(cv_img)

                self.after(0, lambda: self._set_status(
                    f"📝 Found {len(regions)} text region{'s' if len(regions) != 1 else ''}",
                    Colors.ACCENT_GREEN if regions else Colors.TEXT_MUTED,
                ))
            except Exception as e:
                err_msg = str(e)
                self.after(0, lambda msg=err_msg: self._set_status(
                    f"❌ Text detection failed: {msg}", Colors.ACCENT_RED
                ))

        self._run_in_thread(detect)


    def _run_stego_scan(self):
        if self._current_path is None:
            messagebox.showwarning("No Image", "Please open an image first.")
            return

        self._set_status("🕵️ Running steganography analysis...", Colors.ACCENT_YELLOW)

        def scan():
            try:
                result = SteganographyScanner.analyze(self._current_path)
                details = result.details
                is_sus = result.is_suspicious
                conf = result.confidence
                self.after(0, lambda d=details: self._show_analysis_result(
                    "Steganography Analysis", d
                ))
                status = "⚠️ Suspicious" if is_sus else "✅ Likely clean"
                self.after(0, lambda s=status, c=conf, sus=is_sus: self._set_status(
                    f"🕵️ Stego: {s} (confidence: {c:.0%})",
                    Colors.ACCENT_RED if sus else Colors.ACCENT_GREEN,
                ))
            except Exception as e:
                err_msg = str(e)
                self.after(0, lambda msg=err_msg: messagebox.showerror(
                    "Error", f"Steganography scan failed:\n{msg}"
                ))

        self._run_in_thread(scan)

    def _run_watermark_scan(self):
        if self._current_path is None:
            messagebox.showwarning("No Image", "Please open an image first.")
            return

        self._set_status("Checking for watermarks...", Colors.ACCENT_YELLOW)

        def scan():
            try:
                result = WatermarkDetector.detect(self._current_path)
                details = result.details
                has_wm = result.has_watermark
                conf = result.confidence
                self.after(0, lambda d=details: self._show_analysis_result(
                    "Watermark Detection", d
                ))
                status = "⚠️ Watermark likely" if has_wm else "✅ No watermark"
                self.after(0, lambda s=status, c=conf, wm=has_wm: self._set_status(
                    f"💧 {s} (confidence: {c:.0%})",
                    Colors.ACCENT_YELLOW if wm else Colors.ACCENT_GREEN,
                ))
            except Exception as e:
                err_msg = str(e)
                self.after(0, lambda msg=err_msg: messagebox.showerror(
                    "Error", f"Watermark scan failed:\n{msg}"
                ))

        self._run_in_thread(scan)

    def _generate_hash(self):
        if self._current_path is None:
            messagebox.showwarning("No Image", "Please open an image first.")
            return

        self._set_status("#️⃣ Computing hashes...", Colors.ACCENT_YELLOW)

        def compute():
            try:
                result = HashGenerator.compute_all(self._current_path)
                report = HashGenerator.format_report(result)
                sha = result.sha256
                self.after(0, lambda r=report: self._show_analysis_result(
                    "File Hashes", r
                ))
                self.after(0, lambda h=sha: self._set_hash(h))
                self.after(0, lambda: self._set_status(
                    "#️⃣ Hashes computed", Colors.ACCENT_GREEN
                ))
            except Exception as e:
                err_msg = str(e)
                self.after(0, lambda msg=err_msg: messagebox.showerror(
                    "Error", f"Hash computation failed:\n{msg}"
                ))

        self._run_in_thread(compute)

    def _show_analysis_result(self, title: str, report: str):
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("520x400")
        dialog.configure(fg_color=Colors.BG_ELEVATED)
        dialog.transient(self)
        dialog.grab_set()

        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - 520) // 2
        y = self.winfo_y() + (self.winfo_height() - 400) // 2
        dialog.geometry(f"+{x}+{y}")

        ctk.CTkLabel(
            dialog, text=f"📊 {title}",
            font=Fonts.HEADER, text_color=Colors.TEXT_PRIMARY,
        ).pack(padx=Spacing.XL, pady=Spacing.LG, anchor="w")

        text_box = ctk.CTkTextbox(
            dialog, font=Fonts.MONO, fg_color=Colors.BG_CARD,
            text_color=Colors.TEXT_PRIMARY,
            corner_radius=Sizing.CORNER_RADIUS, wrap="word",
        )
        text_box.pack(fill="both", expand=True, padx=Spacing.XL, pady=(0, Spacing.SM))
        text_box.insert("1.0", report)
        text_box.configure(state="disabled")

        def copy_report():
            self.clipboard_clear()
            self.clipboard_append(report)
            copy_btn.configure(text="✅ Copied!")
            dialog.after(1500, lambda: copy_btn.configure(text="📋 Copy to Clipboard"))

        copy_btn = ctk.CTkButton(
            dialog, text="📋 Copy to Clipboard",
            font=Fonts.BODY, fg_color=Colors.BG_HOVER,
            hover_color=Colors.BORDER, text_color=Colors.TEXT_PRIMARY,
            height=Sizing.BUTTON_HEIGHT, corner_radius=Sizing.CORNER_RADIUS,
            command=copy_report,
        )
        copy_btn.pack(padx=Spacing.XL, pady=(0, Spacing.LG))


    def _save_image(self):
        """Open export dialog and save the processed image."""
        image_to_save = self._processed_image or self._current_image
        if image_to_save is None:
            messagebox.showwarning("No Image", "Please open and process an image first.")
            return

        ExportDialog(
            self,
            image=image_to_save,
            original_path=self._current_path or "output.jpg",
            on_export=self._do_export,
        )

    def _do_export(self, output_format, quality, strip_metadata):
        """Execute the export with given settings."""
        image_to_save = self._processed_image or self._current_image
        if image_to_save is None:
            return

        if self._current_path:
            base_dir = os.path.dirname(self._current_path)
            base_name = os.path.splitext(os.path.basename(self._current_path))[0]
        else:
            base_dir = os.path.expanduser("~")
            base_name = "imate_output"

        if output_format:
            ext = FORMAT_EXTENSIONS.get(output_format, '.jpg')
        else:
            ext = os.path.splitext(self._current_path)[1] if self._current_path else '.jpg'

        default_name = f"{base_name}_cleaned{ext}"

        save_path = filedialog.asksaveasfilename(
            title="Save Cleaned Image",
            initialdir=base_dir,
            initialfile=default_name,
            defaultextension=ext,
            filetypes=[
                ("JPEG", "*.jpg *.jpeg"),
                ("PNG", "*.png"),
                ("WebP", "*.webp"),
                ("TIFF", "*.tiff *.tif"),
                ("BMP", "*.bmp"),
                ("All Files", "*.*"),
            ],
        )

        if not save_path:
            return

        self._set_status("💾 Saving...", Colors.ACCENT_YELLOW)

        def save():
            try:
                # Handle custom metadata injection
                inject_data = None
                if self.panel.var_inject_enabled.get():
                    inject_data = self.panel.get_injection_data()

                # Export the image
                result = ExportEngine.export(
                    image_to_save, save_path,
                    quality=quality, output_format=output_format,
                    strip_metadata=strip_metadata,
                )

                # Inject custom metadata if enabled
                if inject_data and not strip_metadata:
                    try:
                        MetadataStripper.inject_metadata(
                            save_path, save_path, inject_data
                        )
                    except Exception:
                        pass  # Non-critical

                self.after(0, lambda: self._on_save_complete(result))

            except Exception as e:
                err_msg = str(e)
                self.after(0, lambda msg=err_msg: messagebox.showerror(
                    "Save Error", f"Failed to save image:\n{msg}"
                ))
                self.after(0, lambda: self._set_status(
                    "❌ Save failed", Colors.ACCENT_RED
                ))

        self._run_in_thread(save)

    def _on_save_complete(self, result: dict):
        self._set_status(
            f"💾 Saved: {os.path.basename(result['path'])} ({result['file_size_human']})",
            Colors.ACCENT_GREEN,
        )
        messagebox.showinfo(
            f"Image saved to:\n{result['path']}\n\n"
            f"Format: {result['format']}\n"
            f"Size: {result['file_size_human']}\n"
            f"Dimensions: {result['dimensions'][0]}×{result['dimensions'][1]}",
        )


    def _run_in_thread(self, func, *args):
        """Run a function in a background thread."""
        thread = threading.Thread(target=func, args=args, daemon=True)
        thread.start()