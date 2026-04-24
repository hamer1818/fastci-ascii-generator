from __future__ import annotations

from pathlib import Path
from tkinter import colorchooser, filedialog

import customtkinter as ctk

from ...config import CHAR_SETS, QUALITY_PRESETS
from ..widgets import SectionCard


THEMES = ["System", "Dark", "Light"]
COLOR_THEMES = ["blue", "dark-blue", "green"]


class SettingsPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.settings = app.settings

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, padx=24, pady=(18, 8), sticky="ew")
        ctk.CTkLabel(header, text="Settings",
                     font=ctk.CTkFont(size=22, weight="bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(header, text="Appearance, defaults, keyboard shortcuts.",
                     text_color=("#64748b", "#8a93a6"),
                     font=ctk.CTkFont(size=12)).grid(row=1, column=0, sticky="w", pady=(2, 0))

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, padx=24, pady=(8, 24), sticky="nsew")
        body.grid_columnconfigure(0, weight=1)

        # Appearance
        self._build_appearance(body).grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._build_defaults(body).grid(row=1, column=0, sticky="ew", pady=(0, 12))
        self._build_output(body).grid(row=2, column=0, sticky="ew", pady=(0, 12))
        self._build_shortcuts(body).grid(row=3, column=0, sticky="ew", pady=(0, 12))

    # ------------------------------------------------------------------
    def _build_appearance(self, parent):
        card = SectionCard(parent, title="Appearance")
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text="Theme").grid(row=1, column=0, padx=14, pady=8, sticky="w")
        self.theme_var = ctk.StringVar(value=self.settings.get("theme", "Dark"))
        ctk.CTkOptionMenu(card, values=THEMES, variable=self.theme_var,
                          command=self._change_theme).grid(
            row=1, column=1, padx=14, pady=8, sticky="e"
        )

        ctk.CTkLabel(card, text="Accent").grid(row=2, column=0, padx=14, pady=8, sticky="w")
        self.color_var = ctk.StringVar(value=self.settings.get("color_theme", "blue"))
        ctk.CTkOptionMenu(card, values=COLOR_THEMES, variable=self.color_var,
                          command=self._change_accent).grid(
            row=2, column=1, padx=14, pady=8, sticky="e"
        )

        ctk.CTkLabel(card, text="Export background").grid(row=3, column=0, padx=14, pady=(8, 14), sticky="w")
        self.bg_btn = ctk.CTkButton(
            card, width=140,
            text=self.settings.get("background_color", "#0b0f14"),
            command=self._pick_color,
        )
        self.bg_btn.grid(row=3, column=1, padx=14, pady=(8, 14), sticky="e")
        return card

    def _build_defaults(self, parent):
        card = SectionCard(parent, title="Defaults")
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text="Default quality").grid(row=1, column=0, padx=14, pady=8, sticky="w")
        self.qvar = ctk.StringVar(value=self.settings.get("default_preset", "Standard"))
        ctk.CTkOptionMenu(card, values=list(QUALITY_PRESETS.keys()), variable=self.qvar,
                          command=lambda v: self.settings.set("default_preset", v)).grid(
            row=1, column=1, padx=14, pady=8, sticky="e"
        )

        ctk.CTkLabel(card, text="Default character set").grid(row=2, column=0, padx=14, pady=8, sticky="w")
        self.cvar = ctk.StringVar(value=self.settings.get("default_char_set", "Classic"))
        ctk.CTkOptionMenu(card, values=list(CHAR_SETS.keys()), variable=self.cvar,
                          command=lambda v: self.settings.set("default_char_set", v)).grid(
            row=2, column=1, padx=14, pady=8, sticky="e"
        )

        self.invert_var = ctk.BooleanVar(value=bool(self.settings.get("invert", False)))
        ctk.CTkCheckBox(card, text="Invert by default",
                        variable=self.invert_var,
                        command=lambda: self.settings.set("invert", self.invert_var.get())
                        ).grid(row=3, column=0, columnspan=2, padx=14, pady=(8, 4), sticky="w")

        self.colored_var = ctk.BooleanVar(value=bool(self.settings.get("colored_output", False)))
        ctk.CTkCheckBox(card, text="Color output by default",
                        variable=self.colored_var,
                        command=lambda: self.settings.set("colored_output", self.colored_var.get())
                        ).grid(row=4, column=0, columnspan=2, padx=14, pady=(4, 14), sticky="w")
        return card

    def _build_output(self, parent):
        card = SectionCard(parent, title="Output")
        card.grid_columnconfigure(0, weight=1)

        self.out_lbl = ctk.CTkLabel(card, text=self.settings.get("output_dir", str(Path.home())),
                                    text_color=("#475569", "#9ca3af"),
                                    wraplength=600, justify="left")
        self.out_lbl.grid(row=1, column=0, padx=14, pady=(0, 6), sticky="w")

        ctk.CTkButton(card, text="Change default output folder",
                      command=self._pick_output, height=34).grid(
            row=2, column=0, padx=14, pady=(0, 14), sticky="w"
        )
        return card

    def _build_shortcuts(self, parent):
        card = SectionCard(parent, title="Keyboard shortcuts")
        shortcuts = [
            ("Ctrl + 1 / 2 / 3", "Jump to Images / Video / Batch"),
            ("Ctrl + ,", "Jump to Settings"),
            ("F1", "About"),
            ("Ctrl + O", "Open file on the current page"),
            ("Ctrl + S", "Export / save"),
            ("Ctrl + C", "Copy ASCII as text"),
        ]
        for i, (keys, desc) in enumerate(shortcuts, start=1):
            ctk.CTkLabel(card, text=keys, font=ctk.CTkFont(size=12, weight="bold")).grid(
                row=i, column=0, padx=(14, 20), pady=6, sticky="w"
            )
            ctk.CTkLabel(card, text=desc, text_color=("#475569", "#9ca3af")).grid(
                row=i, column=1, padx=(0, 14), pady=6, sticky="w"
            )
        # bottom padding
        ctk.CTkLabel(card, text="").grid(row=len(shortcuts) + 1, column=0, pady=6)
        return card

    # ------------------------------------------------------------------
    def _change_theme(self, value):
        self.app.apply_theme(value)
        self.app.notify(f"Theme \u2192 {value}", "info")

    def _change_accent(self, value):
        self.settings.set("color_theme", value)
        self.app.notify("Accent color will apply after restart.", "info")

    def _pick_color(self):
        current = self.settings.get("background_color", "#0b0f14")
        _, hex_color = colorchooser.askcolor(color=current, title="Export background")
        if hex_color:
            self.settings.set("background_color", hex_color)
            self.bg_btn.configure(text=hex_color)

    def _pick_output(self):
        d = filedialog.askdirectory(title="Default output folder")
        if d:
            self.settings.set("output_dir", d)
            self.out_lbl.configure(text=d)
            self.app.notify("Default output folder updated.", "success")
