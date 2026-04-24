# FastCII — ASCII Art Studio

A modern, fast desktop app that turns your images and videos into ASCII art.
Built with Python, CustomTkinter, OpenCV, NumPy, Pillow and MoviePy.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)

---

## Highlights

- **Images → ASCII** in TXT, HTML, PNG or SVG — with optional per-pixel color.
- **Live video playback** as ASCII, with synced audio and resizable preview.
- **Threaded MP4 export** so the UI stays responsive, with a cancel button and progress bar.
- **Batch mode** — point at a folder, get every image converted next door.
- **Eight character sets** out of the box (Classic, Detailed, Blocks, Shades, Simple, Minimal, Binary, Dots) plus four quality presets up to 4K-equivalent detail.
- **Persistent settings**, recent files, themeable UI, keyboard shortcuts and drag-and-drop.

## Quick start

```bash
# clone
git clone https://github.com/hamer1818/fastci-ascii-generator.git
cd fastci-ascii-generator

# create + activate a venv (Windows PowerShell)
python -m venv venv
venv\Scripts\activate

# install deps
pip install -r requirements.txt

# run
python main.py
```

On macOS / Linux replace `venv\Scripts\activate` with `source venv/bin/activate`.

Requires Python 3.10+. FFmpeg is bundled via the `moviepy` dependency, so no separate install is needed for most setups.

## Using it

- **Images page** — Load an image, pick a preset and character set, toggle color, then *Save As…* TXT / HTML / PNG / SVG.
- **Video page** — Load a video for live ASCII playback with audio; *Export as MP4* renders out an ASCII version in the background.
- **Batch page** — Pick an input folder and an output folder; every supported image is converted with the current settings.
- **Settings page** — Theme, accent, background color, default preset / character set / output folder.

### Keyboard shortcuts

| Shortcut        | Action                                  |
|-----------------|-----------------------------------------|
| `Ctrl+1/2/3`    | Jump to Images / Video / Batch          |
| `Ctrl+,`        | Settings                                |
| `F1`            | About                                   |
| `Ctrl+O`        | Open file on the current page           |
| `Ctrl+S`        | Export / save                           |
| `Ctrl+C`        | Copy ASCII as text                      |

Drag-and-drop is supported on the Images page (via `tkinterdnd2`).

## How it works

- **Engine** ([`fastcii/engine.py`](fastcii/engine.py)) — resizes the source with a `0.55` aspect correction for monospace cells, grayscales it, maps each cell to a character from the chosen set and keeps the original RGB for color output.
- **Exporters** ([`fastcii/exporters.py`](fastcii/exporters.py)) — TXT is raw ASCII. HTML/SVG use run-length-encoded `<span>` / `<text>` runs so colored output stays small. PNG renders each character once into a tile, then tints per-pixel via NumPy.
- **Video** ([`fastcii/video.py`](fastcii/video.py)) — live playback reads frames with OpenCV and plays the extracted audio track with pygame, seeking ahead when the render can't keep up. Export pre-renders a character lookup table (`N, ch, cw, 3`), fancy-indexes into it for every frame, and muxes the original audio back in via MoviePy.

## Project layout

```
fastcii/
├── config.py          # constants (char sets, presets, paths)
├── engine.py          # image → (char grid, rgb grid)
├── exporters.py       # TXT / HTML / PNG / SVG writers
├── settings.py        # persistent JSON settings
├── video.py           # playback + threaded export
└── ui/
    ├── app.py         # main window + sidebar nav
    ├── widgets.py     # toast, progress overlay, drop zone, card
    └── pages/
        ├── image_page.py
        ├── video_page.py
        ├── batch_page.py
        ├── settings_page.py
        └── about_page.py
```

Settings are stored at `~/.fastcii/settings.json`. Temporary audio/video files used during playback/export also live there and are cleaned up on exit.

## Development

There are no tests yet. The quickest smoke test is:

```bash
python -c "from fastcii.ui.app import FastCIIApp; a = FastCIIApp(); a.after(500, a.destroy); a.mainloop()"
```

Contributions are welcome — open an issue or a PR.

## License

[MIT](LICENSE) © 2026 hamer1818
