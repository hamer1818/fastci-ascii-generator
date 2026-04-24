import numpy as np
from PIL import Image

ASPECT_CORRECTION = 0.55


def image_to_ascii(image: Image.Image, char_set: str, width: int, invert: bool = False):
    """
    Convert a PIL image to an ASCII representation.

    Returns
    -------
    char_grid : np.ndarray[str] of shape (H, W)
        Per-cell characters chosen from ``char_set``.
    rgb_grid : np.ndarray[uint8] of shape (H, W, 3)
        Per-cell source colors, sampled from the resized image.
    """
    if image.mode != "RGB":
        image = image.convert("RGB")

    src_w, src_h = image.size
    aspect = src_h / src_w if src_w else 1.0
    new_h = max(1, int(width * aspect * ASPECT_CORRECTION))

    resized = image.resize((width, new_h))
    rgb = np.asarray(resized, dtype=np.uint8)
    gray = np.asarray(resized.convert("L"), dtype=np.uint8)

    n = len(char_set)
    if invert:
        idx = ((255 - gray).astype(np.int32) * (n - 1) // 255)
    else:
        idx = (gray.astype(np.int32) * (n - 1) // 255)

    lookup = np.array(list(char_set))
    char_grid = lookup[idx]
    return char_grid, rgb


def grid_to_text(char_grid) -> str:
    return "\n".join("".join(row) for row in char_grid)
