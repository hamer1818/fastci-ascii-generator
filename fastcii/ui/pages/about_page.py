from __future__ import annotations

import webbrowser

import customtkinter as ctk

from ...config import APP_NAME, APP_REPO, APP_TAGLINE, APP_VERSION
from ..widgets import SectionCard


_FEATURES = [
    ("Image \u2192 ASCII", "TXT, HTML, PNG and SVG output \u2014 optional per-pixel color."),
    ("Live video playback", "CV2 + pygame sync, resizable preview, per-frame ASCII."),
    ("Threaded video export", "Renders an ASCII MP4 without freezing the UI, cancelable."),
    ("Batch conversion",     "Point at a folder; get converted files next door."),
    ("Custom character sets","Classic, Blocks, Shades, Minimal, Binary and more."),
    ("Persistent settings",  "Your defaults, theme and output folder survive restarts."),
]


class AboutPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, padx=24, pady=(18, 8), sticky="ew")
        ctk.CTkLabel(header, text="About",
                     font=ctk.CTkFont(size=22, weight="bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(header, text=f"{APP_NAME} \u2014 {APP_TAGLINE}",
                     text_color=("#64748b", "#8a93a6"),
                     font=ctk.CTkFont(size=12)).grid(row=1, column=0, sticky="w", pady=(2, 0))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, padx=24, pady=(8, 24), sticky="nsew")
        body.grid_columnconfigure(0, weight=1)

        hero = SectionCard(body)
        hero.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        hero.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(hero, text=APP_NAME,
                     font=ctk.CTkFont(size=40, weight="bold")).grid(
            row=1, column=0, padx=20, pady=(22, 0), sticky="w"
        )
        ctk.CTkLabel(hero, text=APP_TAGLINE,
                     font=ctk.CTkFont(size=14),
                     text_color=("#475569", "#9ca3af")).grid(
            row=2, column=0, padx=20, pady=(2, 12), sticky="w"
        )
        ctk.CTkLabel(hero, text=f"Version {APP_VERSION}",
                     font=ctk.CTkFont(size=11),
                     text_color=("#94a3b8", "#6b7280")).grid(
            row=3, column=0, padx=20, pady=(0, 16), sticky="w"
        )

        btn_row = ctk.CTkFrame(hero, fg_color="transparent")
        btn_row.grid(row=4, column=0, padx=20, pady=(0, 22), sticky="w")
        ctk.CTkButton(btn_row, text="Open GitHub",
                      command=lambda: webbrowser.open(APP_REPO)).grid(
            row=0, column=0, padx=(0, 8)
        )
        ctk.CTkButton(btn_row, text="Report an issue",
                      fg_color="transparent", border_width=1,
                      border_color=("#cbd5e1", "#3f4450"),
                      text_color=("#0f172a", "#e5e7eb"),
                      hover_color=("#e2e8f0", "#1f232b"),
                      command=lambda: webbrowser.open(APP_REPO + "/issues")).grid(
            row=0, column=1
        )

        features = SectionCard(body, title="What's inside")
        features.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for i, (title, desc) in enumerate(_FEATURES, start=1):
            ctk.CTkLabel(features, text=title,
                         font=ctk.CTkFont(size=13, weight="bold")).grid(
                row=i, column=0, padx=14, pady=(8 if i > 1 else 0, 0), sticky="w"
            )
            ctk.CTkLabel(features, text=desc,
                         text_color=("#475569", "#9ca3af"),
                         wraplength=620, justify="left").grid(
                row=i, column=1, padx=(14, 14), pady=(8 if i > 1 else 0, 0), sticky="w"
            )
        features.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(features, text="").grid(row=len(_FEATURES) + 1, column=0, pady=8)

        credits = SectionCard(body, title="Credits")
        credits.grid(row=2, column=0, sticky="ew")
        ctk.CTkLabel(
            credits,
            text="Built with CustomTkinter, Pillow, OpenCV, MoviePy, NumPy and pygame.\n"
                 "Licensed under MIT. Issues and PRs welcome.",
            text_color=("#475569", "#9ca3af"),
            justify="left",
        ).grid(row=1, column=0, padx=14, pady=(0, 14), sticky="w")
