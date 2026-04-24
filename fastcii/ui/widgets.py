"""Reusable UI widgets: toasts, a modal progress overlay, a drop zone."""
from __future__ import annotations

import customtkinter as ctk

try:
    from tkinterdnd2 import DND_FILES  # noqa: F401
    DND_AVAILABLE = True
except Exception:  # noqa: BLE001
    DND_AVAILABLE = False


# ---------------------------------------------------------------------------
# Toast
# ---------------------------------------------------------------------------


class ToastManager:
    """Stack of auto-dismissing notifications in the bottom-right corner."""

    def __init__(self, root):
        self.root = root
        self._active = []

    def show(self, message: str, kind: str = "info", duration: int = 3200):
        colors = {
            "info":    ("#2563eb", "#1e3a8a"),
            "success": ("#16a34a", "#14532d"),
            "warn":    ("#d97706", "#7c2d12"),
            "error":   ("#dc2626", "#7f1d1d"),
        }
        light, dark = colors.get(kind, colors["info"])

        toast = ctk.CTkFrame(self.root, corner_radius=10, fg_color=(light, dark), border_width=0)
        label = ctk.CTkLabel(
            toast,
            text=message,
            text_color="#ffffff",
            font=ctk.CTkFont(size=13),
            wraplength=360,
            justify="left",
        )
        label.pack(padx=16, pady=10)

        self._active.append(toast)
        self._relayout()

        self.root.after(duration, lambda: self._dismiss(toast))

    def _dismiss(self, toast):
        if toast in self._active:
            self._active.remove(toast)
        try:
            toast.destroy()
        except Exception:
            pass
        self._relayout()

    def _relayout(self):
        self.root.update_idletasks()
        try:
            rw = self.root.winfo_width()
            rh = self.root.winfo_height()
        except Exception:
            return
        y = rh - 24
        for toast in reversed(self._active):
            toast.update_idletasks()
            tw = toast.winfo_reqwidth()
            th = toast.winfo_reqheight()
            x = rw - tw - 24
            y -= th
            toast.place(x=max(8, x), y=max(8, y))
            y -= 8


# ---------------------------------------------------------------------------
# Progress overlay
# ---------------------------------------------------------------------------


class ProgressOverlay(ctk.CTkFrame):
    """Modal-style overlay with a progress bar, status text and optional cancel."""

    def __init__(self, master, on_cancel=None):
        super().__init__(master, corner_radius=14, fg_color=("#f5f7fb", "#1e2228"))
        self.on_cancel = on_cancel
        self.grid_columnconfigure(0, weight=1)

        self.title_lbl = ctk.CTkLabel(
            self, text="Working...", font=ctk.CTkFont(size=16, weight="bold")
        )
        self.title_lbl.grid(row=0, column=0, padx=28, pady=(22, 4), sticky="w")

        self.status_lbl = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12), text_color=("#4b5563", "#9ca3af")
        )
        self.status_lbl.grid(row=1, column=0, padx=28, pady=(0, 12), sticky="w")

        self.bar = ctk.CTkProgressBar(self, width=420)
        self.bar.set(0)
        self.bar.grid(row=2, column=0, padx=28, pady=(0, 6), sticky="ew")

        self.percent_lbl = ctk.CTkLabel(
            self, text="0%", font=ctk.CTkFont(size=11), text_color=("#6b7280", "#9ca3af")
        )
        self.percent_lbl.grid(row=3, column=0, padx=28, pady=(0, 14), sticky="e")

        self.cancel_btn = ctk.CTkButton(
            self, text="Cancel", fg_color="transparent", border_width=1,
            border_color=("#d1d5db", "#3f4450"), text_color=("#111", "#eee"),
            width=100, command=self._cancel,
        )
        self.cancel_btn.grid(row=4, column=0, padx=28, pady=(0, 20), sticky="e")

    def set_title(self, title: str):
        self.title_lbl.configure(text=title)

    def update_progress(self, percent: int, msg: str = ""):
        pct = max(0, min(100, int(percent)))
        self.bar.set(pct / 100.0)
        self.percent_lbl.configure(text=f"{pct}%")
        if msg:
            self.status_lbl.configure(text=msg)

    def show(self):
        self.place(relx=0.5, rely=0.5, anchor="center")
        self.lift()

    def hide(self):
        self.place_forget()

    def _cancel(self):
        if self.on_cancel:
            self.on_cancel()
        self.cancel_btn.configure(text="Canceling...", state="disabled")


# ---------------------------------------------------------------------------
# Drop zone
# ---------------------------------------------------------------------------


class DropZone(ctk.CTkFrame):
    """A large dashed-border area inviting the user to click or drop a file."""

    def __init__(self, master, on_pick, on_drop=None, text="Drop an image here or click to browse",
                 hint="Supported: PNG, JPG, BMP, GIF, WEBP"):
        super().__init__(master, corner_radius=14, fg_color=("#f8fafc", "#16181d"),
                         border_color=("#cbd5e1", "#2a2f38"), border_width=2)
        self.on_pick = on_pick
        self.on_drop = on_drop

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.icon = ctk.CTkLabel(
            self, text="\u2B73",
            font=ctk.CTkFont(size=48, weight="bold"),
            text_color=("#94a3b8", "#4b5563"),
        )
        self.icon.grid(row=1, column=0, pady=(0, 8))

        self.title_lbl = ctk.CTkLabel(
            self, text=text,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#334155", "#cbd5e1"),
        )
        self.title_lbl.grid(row=2, column=0)

        self.hint_lbl = ctk.CTkLabel(
            self, text=hint,
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#6b7280"),
        )
        self.hint_lbl.grid(row=3, column=0, pady=(4, 0), sticky="n")

        for w in (self, self.icon, self.title_lbl, self.hint_lbl):
            w.bind("<Button-1>", lambda e: self.on_pick())
            w.configure(cursor="hand2")

        if DND_AVAILABLE and on_drop is not None:
            try:
                from tkinterdnd2 import DND_FILES as _DND_FILES
                self.drop_target_register(_DND_FILES)
                self.dnd_bind("<<Drop>>", self._handle_drop)
            except Exception:
                pass

    def _handle_drop(self, event):
        raw = event.data.strip()
        if raw.startswith("{") and raw.endswith("}"):
            raw = raw[1:-1]
        path = raw.split("} {")[0].strip("{}")
        if self.on_drop:
            self.on_drop(path)


# ---------------------------------------------------------------------------
# Misc helpers
# ---------------------------------------------------------------------------


class SectionCard(ctk.CTkFrame):
    """Subtle card container used to group controls."""

    def __init__(self, master, title: str | None = None, **kwargs):
        kwargs.setdefault("corner_radius", 12)
        kwargs.setdefault("fg_color", ("#ffffff", "#1b1e24"))
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("border_color", ("#e5e7eb", "#262a33"))
        super().__init__(master, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self._row = 0
        if title:
            lbl = ctk.CTkLabel(
                self, text=title.upper(),
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=("#64748b", "#8a93a6"),
            )
            lbl.grid(row=0, column=0, padx=16, pady=(14, 6), sticky="w")
            self._row = 1
