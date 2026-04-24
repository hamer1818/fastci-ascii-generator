from __future__ import annotations

from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
import pyperclip
from PIL import Image

from ...config import CHAR_SETS, IMAGE_EXTS, OUTPUT_FORMATS, QUALITY_PRESETS
from ...engine import grid_to_text, image_to_ascii
from ...exporters import save_any
from ..widgets import SectionCard


class ImagePage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.settings = app.settings

        self.loaded_image: Image.Image | None = None
        self.loaded_path: Path | None = None
        self.char_grid = None
        self.rgb_grid = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, padx=24, pady=(18, 8), sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header, text="Images",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header, text="Load an image, then tweak style and export to any format.",
            text_color=("#64748b", "#8a93a6"),
            font=ctk.CTkFont(size=12),
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Preview
        self._build_preview(row=1, col=0)

        # Controls
        self._build_controls(row=1, col=1)

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_preview(self, row, col):
        wrap = ctk.CTkFrame(self, fg_color=("#f8fafc", "#15181d"), corner_radius=12)
        wrap.grid(row=row, column=col, padx=(24, 12), pady=(8, 24), sticky="nsew")
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)

        self.textbox = ctk.CTkTextbox(
            wrap, font=("Courier New", 11), wrap="none",
            fg_color=("#ffffff", "#0b0f14"),
            text_color=("#0f172a", "#d1d5db"),
            activate_scrollbars=True,
        )
        self.textbox.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self.textbox.insert(
            "0.0",
            "\n  Welcome to FastCII.\n\n"
            "  \u2022 Click \"Load Image\" on the right, or drop a file here.\n"
            "  \u2022 Pick a quality preset and character set.\n"
            "  \u2022 Export to TXT, HTML, PNG or SVG \u2014 colored if you like.\n",
        )
        self.textbox.configure(state="disabled")

        # DnD (best-effort)
        try:
            from tkinterdnd2 import DND_FILES
            self.textbox.drop_target_register(DND_FILES)
            self.textbox.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            pass

    def _build_controls(self, row, col):
        panel = ctk.CTkFrame(self, fg_color="transparent", width=320)
        panel.grid(row=row, column=col, padx=(12, 24), pady=(8, 24), sticky="ns")
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)

        # Source card
        source = SectionCard(panel, title="Source")
        source.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(
            source, text="Load Image", height=36,
            command=self.open_image,
        ).grid(row=1, column=0, padx=14, pady=(0, 8), sticky="ew")
        self.path_lbl = ctk.CTkLabel(
            source, text="No file loaded",
            text_color=("#64748b", "#8a93a6"),
            font=ctk.CTkFont(size=11),
            wraplength=280, justify="left",
        )
        self.path_lbl.grid(row=2, column=0, padx=14, pady=(0, 12), sticky="w")

        # Style card
        style = SectionCard(panel, title="Style")
        style.grid(row=1, column=0, sticky="ew", pady=(12, 0))

        ctk.CTkLabel(style, text="Quality", font=ctk.CTkFont(size=11),
                     text_color=("#475569", "#9ca3af")).grid(
            row=1, column=0, padx=14, sticky="w"
        )
        self.quality_var = ctk.StringVar(value=self.settings.get("default_preset", "Standard"))
        ctk.CTkOptionMenu(
            style, values=list(QUALITY_PRESETS.keys()),
            variable=self.quality_var, command=lambda _: self.refresh(),
        ).grid(row=2, column=0, padx=14, pady=(2, 8), sticky="ew")

        ctk.CTkLabel(style, text="Character set", font=ctk.CTkFont(size=11),
                     text_color=("#475569", "#9ca3af")).grid(
            row=3, column=0, padx=14, sticky="w"
        )
        self.charset_var = ctk.StringVar(value=self.settings.get("default_char_set", "Classic"))
        ctk.CTkOptionMenu(
            style, values=list(CHAR_SETS.keys()),
            variable=self.charset_var, command=lambda _: self.refresh(),
        ).grid(row=4, column=0, padx=14, pady=(2, 8), sticky="ew")

        self.invert_var = ctk.BooleanVar(value=bool(self.settings.get("invert", False)))
        ctk.CTkCheckBox(
            style, text="Invert (for light backgrounds)",
            variable=self.invert_var, command=self.refresh,
        ).grid(row=5, column=0, padx=14, pady=(6, 4), sticky="w")

        self.colored_var = ctk.BooleanVar(value=bool(self.settings.get("colored_output", False)))
        ctk.CTkCheckBox(
            style, text="Color the output",
            variable=self.colored_var,
        ).grid(row=6, column=0, padx=14, pady=(4, 14), sticky="w")

        # Actions
        actions = SectionCard(panel, title="Export")
        actions.grid(row=2, column=0, sticky="ew", pady=(12, 0))

        ctk.CTkLabel(actions, text="Format", font=ctk.CTkFont(size=11),
                     text_color=("#475569", "#9ca3af")).grid(
            row=1, column=0, padx=14, sticky="w"
        )
        self.format_var = ctk.StringVar(value="PNG")
        ctk.CTkOptionMenu(
            actions, values=list(OUTPUT_FORMATS),
            variable=self.format_var,
        ).grid(row=2, column=0, padx=14, pady=(2, 10), sticky="ew")

        ctk.CTkButton(
            actions, text="Save As...", height=36, command=self.export,
        ).grid(row=3, column=0, padx=14, pady=(0, 6), sticky="ew")
        ctk.CTkButton(
            actions, text="Copy as Text", height=32,
            fg_color="transparent", border_width=1,
            border_color=("#cbd5e1", "#2a2f38"),
            text_color=("#0f172a", "#e5e7eb"),
            hover_color=("#e2e8f0", "#1f232b"),
            command=self.copy_text,
        ).grid(row=4, column=0, padx=14, pady=(0, 14), sticky="ew")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def open_image(self):
        path = filedialog.askopenfilename(
            title="Load image",
            filetypes=[("Image files", " ".join(f"*{e}" for e in IMAGE_EXTS)), ("All files", "*.*")],
        )
        if path:
            self.load(path)

    def load(self, path):
        path = Path(path)
        try:
            self.loaded_image = Image.open(path).convert("RGB")
        except Exception as e:  # noqa: BLE001
            self.app.notify(f"Could not open image: {e}", "error")
            return
        self.loaded_path = path
        self.path_lbl.configure(text=str(path))
        self.settings.add_recent(str(path))
        self.refresh()
        self.app.notify(f"Loaded {path.name}", "success")

    def refresh(self):
        if self.loaded_image is None:
            return
        try:
            preset = self.quality_var.get()
            width = QUALITY_PRESETS.get(preset, 160)
            char_set = CHAR_SETS.get(self.charset_var.get(), next(iter(CHAR_SETS.values())))
            grid, rgb = image_to_ascii(
                self.loaded_image, char_set, width, invert=self.invert_var.get()
            )
        except Exception as e:  # noqa: BLE001
            self.app.notify(f"Render failed: {e}", "error")
            return
        self.char_grid, self.rgb_grid = grid, rgb
        self._render_preview(grid)

    def _render_preview(self, grid):
        text = grid_to_text(grid)
        rows = grid.shape[0]
        cols = grid.shape[1]

        self.update_idletasks()
        avail_w = self.textbox.winfo_width() or 800
        avail_h = self.textbox.winfo_height() or 500
        fs_w = avail_w / max(1, 0.62 * cols)
        fs_h = avail_h / max(1, rows * 1.0)
        font_size = max(2, min(24, int(min(fs_w, fs_h))))

        self.textbox.configure(state="normal", font=("Courier New", font_size))
        self.textbox.delete("0.0", "end")
        self.textbox.insert("0.0", text)
        self.textbox.configure(state="disabled")

    def export(self):
        if self.char_grid is None:
            self.app.notify("Load an image first.", "warn")
            return

        fmt = self.format_var.get()
        ext_map = {"TXT": ".txt", "HTML": ".html", "PNG": ".png", "SVG": ".svg"}
        ext = ext_map.get(fmt, ".txt")

        default_name = (self.loaded_path.stem if self.loaded_path else "ascii") + ext
        initial_dir = self.settings.get("output_dir") or str(Path.home())

        save_path = filedialog.asksaveasfilename(
            title=f"Export as {fmt}",
            defaultextension=ext,
            initialdir=initial_dir,
            initialfile=default_name,
            filetypes=[(f"{fmt} files", f"*{ext}"), ("All files", "*.*")],
        )
        if not save_path:
            return

        try:
            save_any(
                fmt, self.char_grid, self.rgb_grid, save_path,
                colored=self.colored_var.get(),
                bg_hex=self.settings.get("background_color", "#0b0f14"),
            )
        except Exception as e:  # noqa: BLE001
            self.app.notify(f"Export failed: {e}", "error")
            return

        self.settings.set("output_dir", str(Path(save_path).parent))
        self.app.notify(f"Saved \u2192 {Path(save_path).name}", "success")

    def copy_text(self):
        if self.char_grid is None:
            self.app.notify("Nothing to copy.", "warn")
            return
        try:
            pyperclip.copy(grid_to_text(self.char_grid))
            self.app.notify("Copied ASCII to clipboard.", "success")
        except Exception as e:  # noqa: BLE001
            self.app.notify(f"Copy failed: {e}", "error")

    # ------------------------------------------------------------------
    # Shortcuts / event hooks
    # ------------------------------------------------------------------
    def shortcut_open(self):
        self.open_image()

    def shortcut_save(self):
        self.export()

    def shortcut_copy(self):
        self.copy_text()

    def on_shown(self):
        if self.char_grid is not None:
            self.after(60, lambda: self._render_preview(self.char_grid))

    def _on_drop(self, event):
        raw = event.data.strip()
        if raw.startswith("{") and raw.endswith("}"):
            raw = raw[1:-1]
        path = raw.split("} {")[0].strip("{}")
        if path:
            self.load(path)
