from html import escape as _esc
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .engine import grid_to_text


def _load_mono_font(size: int):
    for name in ("consola.ttf", "cour.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _hex(rgb):
    r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
    return f"#{r:02x}{g:02x}{b:02x}"


def save_text(char_grid, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(grid_to_text(char_grid))


def save_html(char_grid, rgb_grid, path, *, colored=True, bg="#0b0f14", fg="#e6e6e6", font_size=10):
    h, w = char_grid.shape
    out = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8">',
        "<title>FastCII Output</title>",
        "<style>",
        f"html,body{{margin:0;background:{bg};color:{fg};}}",
        "body{display:flex;justify-content:center;padding:24px 0;}",
        "pre{font-family:Consolas,'Courier New',monospace;"
        f"font-size:{font_size}px;line-height:1;letter-spacing:0;margin:0;white-space:pre;}}",
        "</style></head><body><pre>",
    ]

    if colored:
        for y in range(h):
            parts = []
            cur_color = None
            buf = []
            for x in range(w):
                color = _hex(rgb_grid[y, x])
                if color != cur_color:
                    if cur_color is not None and buf:
                        parts.append(f'<span style="color:{cur_color}">{_esc("".join(buf))}</span>')
                    cur_color = color
                    buf = [str(char_grid[y, x])]
                else:
                    buf.append(str(char_grid[y, x]))
            if buf:
                parts.append(f'<span style="color:{cur_color}">{_esc("".join(buf))}</span>')
            out.append("".join(parts))
    else:
        for y in range(h):
            out.append(_esc("".join(char_grid[y])))

    out.append("</pre></body></html>")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def save_png(char_grid, rgb_grid, path, *, colored=True, bg=(11, 15, 20), fg=(230, 230, 230), font_size=14):
    h, w = char_grid.shape
    font = _load_mono_font(font_size)
    dummy = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    bbox = dummy.textbbox((0, 0), "A", font=font)
    cw = max(1, bbox[2] - bbox[0])
    ch = max(1, bbox[3] - bbox[1])

    out_w = cw * w
    out_h = ch * h
    img = Image.new("RGB", (out_w, out_h), bg)

    if colored:
        lookup = {}
        for char in np.unique(char_grid):
            sub = Image.new("RGB", (cw, ch), bg)
            d = ImageDraw.Draw(sub)
            d.text((0, 0), str(char), fill=(255, 255, 255), font=font)
            lookup[str(char)] = np.asarray(sub, dtype=np.uint8)

        canvas = np.asarray(img).copy()
        for y in range(h):
            for x in range(w):
                tile = lookup[str(char_grid[y, x])]
                color = rgb_grid[y, x].astype(np.float32) / 255.0
                tinted = (tile.astype(np.float32) * color).astype(np.uint8)
                canvas[y * ch:(y + 1) * ch, x * cw:(x + 1) * cw] = tinted
        img = Image.fromarray(canvas)
    else:
        draw = ImageDraw.Draw(img)
        for y in range(h):
            draw.text((0, y * ch), "".join(char_grid[y]), fill=fg, font=font)

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def save_svg(char_grid, rgb_grid, path, *, colored=True, bg="#0b0f14", fg="#e6e6e6", font_size=10):
    h, w = char_grid.shape
    cw = font_size * 0.6
    line_h = font_size * 1.0
    pad = 12
    svg_w = int(cw * w) + pad * 2
    svg_h = int(line_h * h) + pad * 2

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" '
        f'viewBox="0 0 {svg_w} {svg_h}" shape-rendering="crispEdges">',
        f'<rect width="100%" height="100%" fill="{bg}"/>',
        f'<g font-family="Consolas,Courier New,monospace" font-size="{font_size}" xml:space="preserve">',
    ]

    for y in range(h):
        baseline = y * line_h + font_size + pad
        if colored:
            cur_color = None
            buf = []
            start_x = 0
            for x in range(w):
                color = _hex(rgb_grid[y, x])
                if color != cur_color:
                    if cur_color is not None and buf:
                        text = _esc("".join(buf))
                        out.append(
                            f'<text x="{start_x*cw+pad:.2f}" y="{baseline:.2f}" fill="{cur_color}">{text}</text>'
                        )
                    cur_color = color
                    buf = [str(char_grid[y, x])]
                    start_x = x
                else:
                    buf.append(str(char_grid[y, x]))
            if buf:
                text = _esc("".join(buf))
                out.append(
                    f'<text x="{start_x*cw+pad:.2f}" y="{baseline:.2f}" fill="{cur_color}">{text}</text>'
                )
        else:
            text = _esc("".join(char_grid[y]))
            out.append(f'<text x="{pad}" y="{baseline:.2f}" fill="{fg}">{text}</text>')

    out.append("</g></svg>")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def save_any(fmt: str, char_grid, rgb_grid, path, *, colored=True, bg_hex="#0b0f14"):
    fmt = fmt.upper()
    bg_rgb = tuple(int(bg_hex[i:i + 2], 16) for i in (1, 3, 5))
    if fmt == "TXT":
        save_text(char_grid, path)
    elif fmt == "HTML":
        save_html(char_grid, rgb_grid, path, colored=colored, bg=bg_hex)
    elif fmt == "PNG":
        save_png(char_grid, rgb_grid, path, colored=colored, bg=bg_rgb)
    elif fmt == "SVG":
        save_svg(char_grid, rgb_grid, path, colored=colored, bg=bg_hex)
    else:
        raise ValueError(f"Unknown format: {fmt}")
