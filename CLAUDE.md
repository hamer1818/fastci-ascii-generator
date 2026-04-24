# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Run the app (Windows, with the in-repo venv):
```
venv\Scripts\python main.py
```

Install/refresh deps into the venv:
```
venv\Scripts\python -m pip install -r requirements.txt
```

There is no test suite, linter config, or build step. Quick smoke test:
```
venv\Scripts\python -c "from fastcii.ui.app import FastCIIApp; a=FastCIIApp(); a.after(500, a.destroy); a.mainloop()"
```

## Architecture

The codebase is a Python desktop app built on CustomTkinter. The single-file predecessor is gone — current layout:

```
main.py                     # thin entry, calls fastcii.ui.app.launch()
fastcii/
  config.py                 # char sets, quality presets, paths
  engine.py                 # image → (char_grid, rgb_grid)
  exporters.py              # TXT / HTML / PNG / SVG writers + save_any()
  settings.py               # JSON settings in ~/.fastcii/
  video.py                  # VideoPlayer + threaded export_ascii_video
  ui/
    app.py                  # FastCIIApp: sidebar nav, shortcuts, ToastManager
    widgets.py              # ToastManager, ProgressOverlay, DropZone, SectionCard
    pages/{image,video,batch,settings,about}_page.py
```

### Render pipeline

Every rendered frame goes through `engine.image_to_ascii` ([fastcii/engine.py](fastcii/engine.py)) which returns two NumPy arrays: `char_grid` (H, W) of characters from the active set, and `rgb_grid` (H, W, 3) of sampled colors. Every exporter consumes this pair — that pairing is the contract, do not split them.

- **Live image preview** ([image_page.py](fastcii/ui/pages/image_page.py)) calls `engine.image_to_ascii` then `engine.grid_to_text` and dynamically recomputes the textbox font size based on widget dimensions.
- **Live video preview** ([video_page.py](fastcii/ui/pages/video_page.py)) is the same but driven by `VideoPlayer._loop` ([video.py](fastcii/video.py)) — it seeks frames based on wall-clock elapsed time so playback can skip forward if the render is slow.
- **File exports** ([exporters.py](fastcii/exporters.py)) — TXT is raw. HTML/SVG run-length-encode consecutive same-color cells into a single `<span>` / `<text>` run. PNG pre-renders each unique character as a white-on-black tile, then tints with `tile * (rgb/255)`.
- **Video export** ([video.py:export_ascii_video](fastcii/video.py)) builds a character LUT `(N, ch, cw, 3)` once, then per frame does `lut[idx] * colors[:,:,None,None,:]` and `.transpose(0,2,1,3,4).reshape(...)` to stitch tiles into a full frame. Audio is muxed back on via MoviePy `with_audio`.

### Threading model

- The UI runs on the main Tk thread. **Never touch Tk widgets from a worker thread**; always marshal back with `self.after(0, ...)` — the Video and Batch pages both do this.
- `video.run_export_in_thread(result_cb=..., **export_kwargs)` is the canonical pattern — it returns a `(thread, cancel_setter)` tuple. Cancellation is cooperative via the `cancel_flag` closure.
- The live video `_loop` is NOT threaded; it's just `after(10, ...)` self-scheduling, which is why exports must `player.stop(reset=True)` first to release the `VideoCapture` and audio file handles.

### Settings + persistence

`fastcii.settings.Settings` is the single source of truth for user preferences. It lives at `~/.fastcii/settings.json` and is constructed once by `FastCIIApp.__init__`. Every page takes `app` in its constructor and reads/writes via `self.app.settings`. Temporary playback/export files (`TEMP_AUDIO_FILE`, `TEMP_VIDEO_FILE` in `config.py`) live in the same dir so they get cleaned up centrally.

### Adding a new page

1. Drop `fastcii/ui/pages/{name}_page.py` with a `ctk.CTkFrame` subclass taking `(master, app)`.
2. Import it in `ui/app.py` and add an entry to `_NAV` and `self.pages`.
3. Optional hooks: `on_shown()`, `on_close()`, `shortcut_open/save/copy` (wired to Ctrl+O/S/C via `FastCIIApp._shortcut`).

### Things to know before editing

- `ASPECT_CORRECTION = 0.55` in `engine.py` is the monospace char aspect fudge factor. Changing it changes aspect ratio of every preview and every export. The same factor appears in the video LUT sizing in `video.export_ascii_video`.
- The character set ordering is dark → light. `invert=True` flips the source brightness (`255 - pixel`) rather than reversing the gradient.
- `tkinterdnd2` is a soft dependency — drag/drop calls are wrapped in `try/except` so the app still runs without it.
- `pygame.mixer` is lazily initialized (`_ensure_mixer`). If no audio device is available, playback silently skips audio.
- The toast stack in `ui/widgets.ToastManager` is re-laid-out on every show/dismiss via `.place()` against the root window — if you add pages that overlay content, keep toasts on the root (not the page) so they stay on top.
