from pathlib import Path

APP_NAME = "FastCII"
APP_VERSION = "1.0.0"
APP_TAGLINE = "ASCII Art Studio"
APP_REPO = "https://github.com/hamer1818/fastci-ascii-generator"

CHAR_SETS = {
    "Classic":  r"$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\|()1{}[]?-_+~<>i!lI;:,\"^`'. ",
    "Detailed": "@%#*+=-:. ",
    "Blocks":   "\u2588\u2593\u2592\u2591 ",
    "Shades":   "\u2588\u2586\u2584\u2582\u2581 ",
    "Simple":   "#@%+=-. ",
    "Minimal":  "#. ",
    "Binary":   "10 ",
    "Dots":     "\u25CF\u25C9\u25CE\u25CB\u25E6\u2022\u00B7 ",
}

QUALITY_PRESETS = {
    "Retro (Low)": 80,
    "Standard":    160,
    "High":        320,
    "Ultra (4K)":  640,
}

OUTPUT_FORMATS = ("TXT", "HTML", "PNG", "SVG")

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tiff")
VIDEO_EXTS = (".mp4", ".avi", ".mov", ".mkv", ".webm")

CONFIG_DIR = Path.home() / ".fastcii"
SETTINGS_FILE = CONFIG_DIR / "settings.json"
TEMP_AUDIO_FILE = CONFIG_DIR / "temp_audio.wav"
TEMP_VIDEO_FILE = CONFIG_DIR / "temp_video_export.mp4"
