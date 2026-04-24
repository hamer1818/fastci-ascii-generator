from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image

from ...config import CHAR_SETS, IMAGE_EXTS, OUTPUT_FORMATS, QUALITY_PRESETS
from ...engine import image_to_ascii
from ...exporters import save_any
from ..widgets import ProgressOverlay, SectionCard


class BatchPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.settings = app.settings

        self.input_dir: Path | None = None
        self.output_dir: Path | None = None
        self._worker: threading.Thread | None = None
        self._cancel = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, padx=24, pady=(18, 8), sticky="ew")
        ctk.CTkLabel(header, text="Batch",
                     font=ctk.CTkFont(size=22, weight="bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(header,
                     text="Run the same conversion across every image in a folder.",
                     text_color=("#64748b", "#8a93a6"),
                     font=ctk.CTkFont(size=12)).grid(row=1, column=0, sticky="w", pady=(2, 0))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, padx=24, pady=(8, 24), sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        # Source
        src = SectionCard(body, title="Input folder")
        src.grid(row=0, column=0, padx=(0, 8), pady=(0, 12), sticky="new")
        ctk.CTkButton(src, text="Choose input folder",
                      command=self._pick_input, height=36).grid(
            row=1, column=0, padx=14, pady=(0, 8), sticky="ew"
        )
        self.in_lbl = ctk.CTkLabel(src, text="Not selected",
                                   text_color=("#64748b", "#8a93a6"),
                                   wraplength=380, justify="left")
        self.in_lbl.grid(row=2, column=0, padx=14, pady=(0, 14), sticky="w")
        self.count_lbl = ctk.CTkLabel(src, text="", font=ctk.CTkFont(size=11),
                                      text_color=("#64748b", "#8a93a6"))
        self.count_lbl.grid(row=3, column=0, padx=14, pady=(0, 10), sticky="w")

        # Output
        dest = SectionCard(body, title="Output folder")
        dest.grid(row=0, column=1, padx=(8, 0), pady=(0, 12), sticky="new")
        ctk.CTkButton(dest, text="Choose output folder",
                      command=self._pick_output, height=36).grid(
            row=1, column=0, padx=14, pady=(0, 8), sticky="ew"
        )
        self.out_lbl = ctk.CTkLabel(dest, text="Not selected",
                                    text_color=("#64748b", "#8a93a6"),
                                    wraplength=380, justify="left")
        self.out_lbl.grid(row=2, column=0, padx=14, pady=(0, 20), sticky="w")

        # Options
        opts = SectionCard(body, title="Options")
        opts.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        for i in range(4):
            opts.grid_columnconfigure(i, weight=1)

        ctk.CTkLabel(opts, text="Quality").grid(row=1, column=0, padx=14, sticky="w")
        ctk.CTkLabel(opts, text="Character set").grid(row=1, column=1, padx=14, sticky="w")
        ctk.CTkLabel(opts, text="Format").grid(row=1, column=2, padx=14, sticky="w")
        ctk.CTkLabel(opts, text="").grid(row=1, column=3, padx=14, sticky="w")

        self.quality_var = ctk.StringVar(value=self.settings.get("default_preset", "Standard"))
        ctk.CTkOptionMenu(opts, values=list(QUALITY_PRESETS.keys()),
                          variable=self.quality_var).grid(
            row=2, column=0, padx=14, pady=(2, 14), sticky="ew"
        )

        self.charset_var = ctk.StringVar(value=self.settings.get("default_char_set", "Classic"))
        ctk.CTkOptionMenu(opts, values=list(CHAR_SETS.keys()),
                          variable=self.charset_var).grid(
            row=2, column=1, padx=14, pady=(2, 14), sticky="ew"
        )

        self.format_var = ctk.StringVar(value="PNG")
        ctk.CTkOptionMenu(opts, values=list(OUTPUT_FORMATS),
                          variable=self.format_var).grid(
            row=2, column=2, padx=14, pady=(2, 14), sticky="ew"
        )

        options_right = ctk.CTkFrame(opts, fg_color="transparent")
        options_right.grid(row=2, column=3, padx=14, pady=(0, 14), sticky="w")
        self.invert_var = ctk.BooleanVar(value=False)
        self.colored_var = ctk.BooleanVar(value=bool(self.settings.get("colored_output", False)))
        ctk.CTkCheckBox(options_right, text="Invert", variable=self.invert_var).grid(
            row=0, column=0, sticky="w"
        )
        ctk.CTkCheckBox(options_right, text="Color", variable=self.colored_var).grid(
            row=1, column=0, sticky="w", pady=(4, 0)
        )

        # Run
        run_card = SectionCard(body, title="Run")
        run_card.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.run_btn = ctk.CTkButton(
            run_card, text="Start batch conversion", height=40,
            command=self.run_batch,
        )
        self.run_btn.grid(row=1, column=0, padx=14, pady=(0, 14), sticky="ew")

        self.progress = ProgressOverlay(self, on_cancel=self._cancel_batch)

    # ------------------------------------------------------------------
    def _pick_input(self):
        d = filedialog.askdirectory(title="Input folder")
        if not d:
            return
        self.input_dir = Path(d)
        self.in_lbl.configure(text=str(self.input_dir))
        files = self._list_images()
        self.count_lbl.configure(text=f"{len(files)} image(s) found.")

    def _pick_output(self):
        d = filedialog.askdirectory(title="Output folder")
        if not d:
            return
        self.output_dir = Path(d)
        self.out_lbl.configure(text=str(self.output_dir))

    def _list_images(self):
        if not self.input_dir:
            return []
        return [p for p in sorted(self.input_dir.iterdir())
                if p.is_file() and p.suffix.lower() in IMAGE_EXTS]

    # ------------------------------------------------------------------
    def run_batch(self):
        if not self.input_dir or not self.output_dir:
            self.app.notify("Choose both input and output folders first.", "warn")
            return
        files = self._list_images()
        if not files:
            self.app.notify("No supported images in the input folder.", "warn")
            return

        fmt = self.format_var.get()
        ext_map = {"TXT": ".txt", "HTML": ".html", "PNG": ".png", "SVG": ".svg"}
        ext = ext_map.get(fmt, ".txt")
        char_set = CHAR_SETS.get(self.charset_var.get(), next(iter(CHAR_SETS.values())))
        width = QUALITY_PRESETS.get(self.quality_var.get(), 160)
        invert = self.invert_var.get()
        colored = self.colored_var.get()
        bg_hex = self.settings.get("background_color", "#0b0f14")

        self._cancel = False
        self.progress.set_title("Batch conversion")
        self.progress.update_progress(0, f"0 / {len(files)}")
        self.progress.show()
        self.run_btn.configure(state="disabled")

        def worker():
            ok = 0
            fail = 0
            for i, src in enumerate(files, start=1):
                if self._cancel:
                    break
                dst = self.output_dir / (src.stem + ext)
                try:
                    img = Image.open(src).convert("RGB")
                    grid, rgb = image_to_ascii(img, char_set, width, invert=invert)
                    save_any(fmt, grid, rgb, dst, colored=colored, bg_hex=bg_hex)
                    ok += 1
                except Exception:  # noqa: BLE001
                    fail += 1
                pct = int(i / len(files) * 100)
                msg = f"{i} / {len(files)} \u2014 {src.name}"
                self.after(0, lambda p=pct, m=msg: self.progress.update_progress(p, m))

            self.after(0, lambda: self._finish_batch(ok, fail, self._cancel))

        t = threading.Thread(target=worker, daemon=True)
        self._worker = t
        t.start()

    def _cancel_batch(self):
        self._cancel = True

    def _finish_batch(self, ok, fail, canceled):
        self.progress.hide()
        self.progress.cancel_btn.configure(text="Cancel", state="normal")
        self.run_btn.configure(state="normal")
        if canceled:
            self.app.notify(f"Batch canceled. {ok} done, {fail} failed.", "warn")
        elif fail:
            self.app.notify(f"Finished with {fail} error(s). {ok} succeeded.", "warn")
        else:
            self.app.notify(f"Batch done. {ok} file(s) saved.", "success")
