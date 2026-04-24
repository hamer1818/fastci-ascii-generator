from __future__ import annotations

import customtkinter as ctk

from ..config import APP_NAME, APP_TAGLINE, APP_VERSION
from ..settings import Settings
from .widgets import ToastManager
from .pages.image_page import ImagePage
from .pages.video_page import VideoPage
from .pages.batch_page import BatchPage
from .pages.settings_page import SettingsPage
from .pages.about_page import AboutPage


_NAV = [
    ("image",    "\U0001F5BC  Images",    "Convert images to ASCII art"),
    ("video",    "\U0001F3AC  Video",     "Live playback and export"),
    ("batch",    "\U0001F4E6  Batch",     "Convert a whole folder"),
    ("settings", "\u2699  Settings",      "Defaults and appearance"),
    ("about",    "\u2139  About",         "About FastCII"),
]


class FastCIIApp(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        self.settings = Settings()
        ctk.set_appearance_mode(self.settings.get("theme", "Dark"))
        ctk.set_default_color_theme(self.settings.get("color_theme", "blue"))

        self.title(f"{APP_NAME} \u2014 {APP_TAGLINE}")
        geom = self.settings.get("window_geometry", "1280x820")
        try:
            self.geometry(geom)
        except Exception:
            self.geometry("1280x820")
        self.minsize(1024, 640)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.toast = ToastManager(self)

        self._build_sidebar()
        self._build_content()
        self._bind_shortcuts()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show_page("image")

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_sidebar(self):
        bar = ctk.CTkFrame(self, width=232, corner_radius=0, fg_color=("#f1f5f9", "#141619"))
        bar.grid(row=0, column=0, sticky="nsew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)

        brand = ctk.CTkFrame(bar, fg_color="transparent")
        brand.grid(row=0, column=0, padx=20, pady=(24, 18), sticky="ew")
        ctk.CTkLabel(
            brand, text=APP_NAME,
            font=ctk.CTkFont(size=26, weight="bold"),
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            brand, text=APP_TAGLINE,
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#808796"),
        ).grid(row=1, column=0, sticky="w")

        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        for i, (key, label, tooltip) in enumerate(_NAV, start=1):
            btn = ctk.CTkButton(
                bar, text=label, anchor="w",
                fg_color="transparent",
                text_color=("#1f2937", "#e5e7eb"),
                hover_color=("#e2e8f0", "#242831"),
                corner_radius=10, height=40,
                font=ctk.CTkFont(size=13),
                command=lambda k=key: self.show_page(k),
            )
            btn.grid(row=i, column=0, padx=14, pady=3, sticky="ew")
            self._nav_buttons[key] = btn

        # spacer
        bar.grid_rowconfigure(len(_NAV) + 1, weight=1)

        footer = ctk.CTkFrame(bar, fg_color="transparent")
        footer.grid(row=len(_NAV) + 2, column=0, padx=20, pady=(8, 16), sticky="sew")
        ctk.CTkLabel(
            footer, text=f"v{APP_VERSION}",
            font=ctk.CTkFont(size=10),
            text_color=("#94a3b8", "#5f6572"),
        ).grid(row=0, column=0, sticky="w")

    def _build_content(self):
        self.container = ctk.CTkFrame(self, fg_color=("#ffffff", "#0f1114"))
        self.container.grid(row=0, column=1, sticky="nsew")
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.pages = {
            "image":    ImagePage(self.container, self),
            "video":    VideoPage(self.container, self),
            "batch":    BatchPage(self.container, self),
            "settings": SettingsPage(self.container, self),
            "about":    AboutPage(self.container, self),
        }
        for p in self.pages.values():
            p.grid(row=0, column=0, sticky="nsew")

    def _bind_shortcuts(self):
        self.bind("<Control-1>", lambda e: self.show_page("image"))
        self.bind("<Control-2>", lambda e: self.show_page("video"))
        self.bind("<Control-3>", lambda e: self.show_page("batch"))
        self.bind("<Control-comma>", lambda e: self.show_page("settings"))
        self.bind("<F1>", lambda e: self.show_page("about"))
        self.bind("<Control-o>", lambda e: self._shortcut("open"))
        self.bind("<Control-s>", lambda e: self._shortcut("save"))
        self.bind("<Control-c>", lambda e: self._shortcut("copy"))

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def show_page(self, key: str):
        if key not in self.pages:
            return
        self.pages[key].tkraise()
        for k, btn in self._nav_buttons.items():
            if k == key:
                btn.configure(fg_color=("#3b82f6", "#1d4ed8"), text_color="#ffffff")
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=("#1f2937", "#e5e7eb"),
                )
        self._current_page = key
        page = self.pages[key]
        if hasattr(page, "on_shown"):
            try:
                page.on_shown()
            except Exception:
                pass

    def _shortcut(self, name: str):
        page = self.pages.get(getattr(self, "_current_page", "image"))
        method = getattr(page, f"shortcut_{name}", None)
        if callable(method):
            try:
                method()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def notify(self, message: str, kind: str = "info"):
        self.toast.show(message, kind)

    def apply_theme(self, theme: str):
        ctk.set_appearance_mode(theme)
        self.settings.set("theme", theme)

    def _on_close(self):
        try:
            self.settings.set("window_geometry", self.winfo_geometry().split("+")[0])
        except Exception:
            pass
        for page in self.pages.values():
            if hasattr(page, "on_close"):
                try:
                    page.on_close()
                except Exception:
                    pass
        self.destroy()


def launch():
    app = FastCIIApp()
    app.mainloop()
