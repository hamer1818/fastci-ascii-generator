from __future__ import annotations

from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image

from ...config import CHAR_SETS, QUALITY_PRESETS, VIDEO_EXTS
from ...engine import grid_to_text, image_to_ascii
from ...video import VideoPlayer, run_export_in_thread
from ..widgets import ProgressOverlay, SectionCard


class VideoPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.settings = app.settings

        self.video_path: Path | None = None
        self.player = VideoPlayer(self._on_frame)
        self._export_cancel = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, padx=24, pady=(18, 8), sticky="ew")
        ctk.CTkLabel(header, text="Video",
                     font=ctk.CTkFont(size=22, weight="bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(header,
                     text="Watch live ASCII playback, then render it out as an MP4.",
                     text_color=("#64748b", "#8a93a6"),
                     font=ctk.CTkFont(size=12)).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Preview
        self._build_preview()

        # Controls
        self._build_controls()

        # Progress overlay
        self.progress = ProgressOverlay(self, on_cancel=self._cancel_export)

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_preview(self):
        wrap = ctk.CTkFrame(self, fg_color=("#f8fafc", "#15181d"), corner_radius=12)
        wrap.grid(row=1, column=0, padx=(24, 12), pady=(8, 24), sticky="nsew")
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)

        self.textbox = ctk.CTkTextbox(
            wrap, font=("Courier New", 10), wrap="none",
            fg_color=("#ffffff", "#0b0f14"),
            text_color=("#0f172a", "#d1d5db"),
        )
        self.textbox.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self.textbox.insert("0.0", "\n  Load a video to start live ASCII playback.\n")
        self.textbox.configure(state="disabled")

    def _build_controls(self):
        panel = ctk.CTkFrame(self, fg_color="transparent", width=320)
        panel.grid(row=1, column=1, padx=(12, 24), pady=(8, 24), sticky="ns")
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)

        # Source
        source = SectionCard(panel, title="Source")
        source.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(source, text="Load Video", height=36,
                      command=self.open_video).grid(row=1, column=0, padx=14, pady=(0, 8), sticky="ew")
        self.path_lbl = ctk.CTkLabel(
            source, text="No video loaded",
            text_color=("#64748b", "#8a93a6"),
            font=ctk.CTkFont(size=11),
            wraplength=280, justify="left",
        )
        self.path_lbl.grid(row=2, column=0, padx=14, pady=(0, 10), sticky="w")

        self.play_btn = ctk.CTkButton(
            source, text="Pause", height=34,
            state="disabled", command=self.toggle_play,
            fg_color=("#f59e0b", "#b45309"),
        )
        self.play_btn.grid(row=3, column=0, padx=14, pady=(0, 14), sticky="ew")

        # Style
        style = SectionCard(panel, title="Style")
        style.grid(row=1, column=0, sticky="ew", pady=(12, 0))

        ctk.CTkLabel(style, text="Quality", font=ctk.CTkFont(size=11),
                     text_color=("#475569", "#9ca3af")).grid(row=1, column=0, padx=14, sticky="w")
        self.quality_var = ctk.StringVar(value=self.settings.get("default_preset", "Standard"))
        ctk.CTkOptionMenu(style, values=list(QUALITY_PRESETS.keys()),
                          variable=self.quality_var).grid(
            row=2, column=0, padx=14, pady=(2, 8), sticky="ew"
        )

        ctk.CTkLabel(style, text="Character set", font=ctk.CTkFont(size=11),
                     text_color=("#475569", "#9ca3af")).grid(row=3, column=0, padx=14, sticky="w")
        self.charset_var = ctk.StringVar(value=self.settings.get("default_char_set", "Classic"))
        ctk.CTkOptionMenu(style, values=list(CHAR_SETS.keys()),
                          variable=self.charset_var).grid(
            row=4, column=0, padx=14, pady=(2, 8), sticky="ew"
        )

        self.invert_var = ctk.BooleanVar(value=bool(self.settings.get("invert", False)))
        ctk.CTkCheckBox(style, text="Invert", variable=self.invert_var).grid(
            row=5, column=0, padx=14, pady=(6, 4), sticky="w"
        )
        self.colored_var = ctk.BooleanVar(value=bool(self.settings.get("colored_output", False)))
        ctk.CTkCheckBox(style, text="Color the exported video",
                        variable=self.colored_var).grid(
            row=6, column=0, padx=14, pady=(4, 14), sticky="w"
        )

        # Export
        export_card = SectionCard(panel, title="Export")
        export_card.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        self.export_btn = ctk.CTkButton(
            export_card, text="Export as MP4", height=36,
            state="disabled", command=self.export,
        )
        self.export_btn.grid(row=1, column=0, padx=14, pady=(0, 14), sticky="ew")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def open_video(self):
        path = filedialog.askopenfilename(
            title="Load video",
            filetypes=[("Video files", " ".join(f"*{e}" for e in VIDEO_EXTS)), ("All files", "*.*")],
        )
        if path:
            self.load(path)

    def load(self, path):
        try:
            self.player.load(path, self.app)
        except Exception as e:  # noqa: BLE001
            self.app.notify(f"Could not load video: {e}", "error")
            return
        self.video_path = Path(path)
        self.path_lbl.configure(text=str(self.video_path))
        self.play_btn.configure(state="normal", text="Pause")
        self.export_btn.configure(state="normal")
        self.settings.add_recent(str(self.video_path))
        self.app.notify(f"Playing {self.video_path.name}", "info")

    def toggle_play(self):
        self.player.toggle()
        self.play_btn.configure(text="Pause" if self.player.is_playing else "Play")

    def _on_frame(self, pil_image):
        try:
            char_set = CHAR_SETS.get(self.charset_var.get(), next(iter(CHAR_SETS.values())))
            width = QUALITY_PRESETS.get(self.quality_var.get(), 160)
            grid, _ = image_to_ascii(pil_image, char_set, width, invert=self.invert_var.get())
        except Exception:
            return
        text = grid_to_text(grid)
        rows = grid.shape[0]
        cols = grid.shape[1]

        avail_w = self.textbox.winfo_width() or 800
        avail_h = self.textbox.winfo_height() or 480
        fs_w = avail_w / max(1, 0.62 * cols)
        fs_h = avail_h / max(1, rows * 1.0)
        font_size = max(2, min(18, int(min(fs_w, fs_h))))

        self.textbox.configure(state="normal", font=("Courier New", font_size))
        self.textbox.delete("0.0", "end")
        self.textbox.insert("0.0", text)
        self.textbox.configure(state="disabled")

    def export(self):
        if self.video_path is None:
            self.app.notify("Load a video first.", "warn")
            return

        default_name = self.video_path.stem + "_ascii.mp4"
        initial_dir = self.settings.get("output_dir") or str(Path.home())
        save_path = filedialog.asksaveasfilename(
            title="Export ASCII video",
            defaultextension=".mp4",
            initialdir=initial_dir,
            initialfile=default_name,
            filetypes=[("MP4 video", "*.mp4")],
        )
        if not save_path:
            return

        self.settings.set("output_dir", str(Path(save_path).parent))

        # Pause live playback (it fights for CPU + file handles)
        was_playing = self.player.is_playing
        self.player.stop(reset=True)
        self.play_btn.configure(state="disabled", text="Play")
        self.export_btn.configure(state="disabled")

        self.progress.set_title("Exporting video")
        self.progress.update_progress(0, "Preparing...")
        self.progress.show()

        char_set = CHAR_SETS.get(self.charset_var.get(), next(iter(CHAR_SETS.values())))
        width = QUALITY_PRESETS.get(self.quality_var.get(), 160)

        _, cancel = run_export_in_thread(
            video_path=str(self.video_path),
            save_path=save_path,
            char_set=char_set,
            grid_width=width,
            invert=self.invert_var.get(),
            colored=self.colored_var.get(),
            progress_cb=self._progress_cb,
            result_cb=self._result_cb,
        )
        self._export_cancel = cancel
        self._was_playing_before_export = was_playing

    def _progress_cb(self, pct, msg):
        # Called from worker thread -> schedule on UI thread
        self.after(0, lambda: self.progress.update_progress(pct, msg))

    def _result_cb(self, status, payload):
        self.after(0, lambda: self._finish_export(status, payload))

    def _finish_export(self, status, payload):
        self.progress.hide()
        self.progress.cancel_btn.configure(text="Cancel", state="normal")
        self._export_cancel = None
        self.export_btn.configure(state="normal")
        self.play_btn.configure(state="normal", text="Play")
        if status == "ok":
            if payload:
                self.app.notify("Export complete.", "success")
            else:
                self.app.notify("Export canceled.", "warn")
        else:
            self.app.notify(f"Export failed: {payload}", "error")

    def _cancel_export(self):
        if self._export_cancel:
            self._export_cancel()

    # ------------------------------------------------------------------
    # Hooks
    # ------------------------------------------------------------------
    def shortcut_open(self):
        self.open_video()

    def on_close(self):
        self.player.stop(reset=True)
