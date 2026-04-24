from __future__ import annotations

import os
import time
import threading
from pathlib import Path

import cv2
import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFont
from moviepy import VideoFileClip

from .config import TEMP_AUDIO_FILE, TEMP_VIDEO_FILE, CONFIG_DIR
from .engine import ASPECT_CORRECTION


CONFIG_DIR.mkdir(parents=True, exist_ok=True)

_MIXER_READY = False


def _ensure_mixer():
    global _MIXER_READY
    if _MIXER_READY:
        return
    try:
        pygame.mixer.init()
        _MIXER_READY = True
    except pygame.error:
        _MIXER_READY = False


class VideoPlayer:
    """Plays a video file, feeding each frame to ``on_frame`` (a PIL.Image)."""

    def __init__(self, on_frame):
        self.on_frame = on_frame
        self.cap = None
        self.is_playing = False
        self.path = None
        self.start_time = 0.0
        self._after_id = None
        self._root = None

    # ---- public API ---------------------------------------------------
    def load(self, path, root):
        self.stop(reset=True)
        self._root = root
        self.path = str(path)
        self.cap = cv2.VideoCapture(self.path)
        if not self.cap.isOpened():
            self.cap = None
            raise RuntimeError("Could not open video file.")

        _ensure_mixer()
        try:
            clip = VideoFileClip(self.path)
            if clip.audio is not None:
                clip.audio.write_audiofile(str(TEMP_AUDIO_FILE), logger=None)
                if _MIXER_READY:
                    pygame.mixer.music.load(str(TEMP_AUDIO_FILE))
                    pygame.mixer.music.play()
            clip.close()
        except Exception:
            pass

        self.start_time = time.time()
        self.is_playing = True
        self._loop()

    def toggle(self):
        if not self.cap:
            return
        self.is_playing = not self.is_playing
        if self.is_playing:
            if _MIXER_READY:
                pygame.mixer.music.unpause()
            self.start_time = time.time() - (self.cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
            self._loop()
        else:
            if _MIXER_READY:
                pygame.mixer.music.pause()

    def stop(self, reset=True):
        self.is_playing = False
        if self._after_id and self._root:
            try:
                self._root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

        if _MIXER_READY:
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
            except pygame.error:
                pass

        if reset and self.cap is not None:
            self.cap.release()
            self.cap = None
            self.path = None

        try:
            if TEMP_AUDIO_FILE.exists():
                TEMP_AUDIO_FILE.unlink()
        except OSError:
            pass

    # ---- internal -----------------------------------------------------
    def _loop(self):
        if not (self.cap and self.cap.isOpened() and self.is_playing):
            return

        fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        elapsed = time.time() - self.start_time
        target = int(elapsed * fps)
        current = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
        total = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))

        if total > 0 and target >= total:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.start_time = time.time()
            if _MIXER_READY:
                try:
                    pygame.mixer.music.play()
                except pygame.error:
                    pass
            target = 0

        if target > current + 1:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, target)

        ret, frame = self.cap.read()
        if ret:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil = Image.fromarray(rgb)
            try:
                self.on_frame(pil)
            except Exception:
                pass
            if self._root:
                self._after_id = self._root.after(10, self._loop)


def _prepare_char_lut(char_set, font_size, colored):
    """Return (char_images, cw, ch). char_images is (N, ch, cw, 3) float if colored else uint8."""
    for name in ("consola.ttf", "cour.ttf", "DejaVuSansMono.ttf"):
        try:
            font = ImageFont.truetype(name, font_size)
            break
        except OSError:
            continue
    else:
        font = ImageFont.load_default()

    dummy = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    bbox = dummy.textbbox((0, 0), "A", font=font)
    cw = max(1, bbox[2] - bbox[0])
    ch = max(1, bbox[3] - bbox[1])

    tiles = []
    for char in char_set:
        tile = Image.new("RGB", (cw, ch), "black")
        draw = ImageDraw.Draw(tile)
        draw.text((0, 0), char, fill="white", font=font)
        tiles.append(np.array(tile, dtype=np.uint8))

    arr = np.stack(tiles)  # (N, ch, cw, 3)
    if colored:
        arr = arr.astype(np.float32) / 255.0  # mask in [0, 1]
    return arr, cw, ch


def export_ascii_video(
    video_path: str,
    save_path: str,
    char_set: str,
    grid_width: int,
    invert: bool = False,
    colored: bool = False,
    progress_cb=None,
    cancel_flag=None,
):
    """Render an ASCII rasterized version of ``video_path`` to ``save_path``.

    ``progress_cb(percent: int, msg: str)`` is called periodically.
    ``cancel_flag`` is a callable returning True to abort.
    """
    if progress_cb is None:
        progress_cb = lambda *_: None
    if cancel_flag is None:
        cancel_flag = lambda: False

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError("Could not open source video.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0

    ret, first = cap.read()
    if not ret:
        cap.release()
        raise RuntimeError("Could not read first frame.")
    src_h, src_w = first.shape[:2]
    aspect = src_h / src_w if src_w else 1.0
    grid_h = max(1, int(grid_width * aspect * ASPECT_CORRECTION))

    estimated_font_size = int((src_w / grid_width) / 0.6)
    font_size = max(10, estimated_font_size)

    lut, cw, ch = _prepare_char_lut(char_set, font_size, colored)
    out_w = cw * grid_width
    out_h = ch * grid_h
    if out_w % 2: out_w += 1
    if out_h % 2: out_h += 1

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    temp = str(TEMP_VIDEO_FILE)
    writer = cv2.VideoWriter(temp, fourcc, fps, (out_w, out_h))
    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Could not open video writer.")

    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    ascii_len = len(char_set)
    frame_count = 0

    try:
        while True:
            if cancel_flag():
                progress_cb(0, "Canceled")
                writer.release()
                cap.release()
                try:
                    if Path(temp).exists():
                        Path(temp).unlink()
                except OSError:
                    pass
                return False

            ret, frame = cap.read()
            if not ret:
                break

            small = cv2.resize(frame, (grid_width, grid_h))
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            if invert:
                idx = ((255 - gray).astype(np.int32) * (ascii_len - 1) // 255)
            else:
                idx = (gray.astype(np.int32) * (ascii_len - 1) // 255)

            if colored:
                rgb_small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                mask = lut[idx]  # (H, W, ch, cw, 3) float in [0,1]
                colors = rgb_small.astype(np.float32)[:, :, None, None, :]
                tinted = (mask * colors).astype(np.uint8)
                big_rgb = tinted.transpose(0, 2, 1, 3, 4).reshape(grid_h * ch, grid_width * cw, 3)
                big_bgr = cv2.cvtColor(big_rgb, cv2.COLOR_RGB2BGR)
            else:
                tiles = lut[idx]  # (H, W, ch, cw, 3) uint8 white-on-black
                big_rgb = tiles.transpose(0, 2, 1, 3, 4).reshape(grid_h * ch, grid_width * cw, 3)
                big_bgr = big_rgb  # white-on-black is same in RGB/BGR

            if big_bgr.shape[0] != out_h or big_bgr.shape[1] != out_w:
                padded = np.zeros((out_h, out_w, 3), dtype=np.uint8)
                padded[:big_bgr.shape[0], :big_bgr.shape[1]] = big_bgr
                big_bgr = padded

            writer.write(big_bgr)
            frame_count += 1
            if frame_count % 5 == 0 and total_frames > 0:
                pct = int(frame_count / total_frames * 100)
                progress_cb(pct, f"Rendering {frame_count}/{total_frames}")

    finally:
        writer.release()
        cap.release()

    progress_cb(98, "Muxing audio...")
    try:
        rendered = VideoFileClip(temp)
        original = VideoFileClip(str(video_path))
        if original.audio is not None:
            rendered = rendered.with_audio(original.audio)
        rendered.write_videofile(str(save_path), codec="libx264", audio_codec="aac", logger=None)
        rendered.close()
        original.close()
    except Exception:
        # fallback: keep silent render
        try:
            Path(temp).replace(save_path)
            progress_cb(100, "Done (no audio)")
            return True
        except OSError:
            raise

    try:
        if Path(temp).exists():
            Path(temp).unlink()
    except OSError:
        pass

    progress_cb(100, "Done")
    return True


def run_export_in_thread(*, result_cb=None, **export_kwargs):
    """Launch ``export_ascii_video`` in a daemon thread.

    ``result_cb(status, payload)`` fires when finished:
        status == "ok"     -> payload is the return value
        status == "error"  -> payload is the exception
    Returns ``(thread, cancel_setter)``.
    """
    cancel = {"v": False}
    export_kwargs["cancel_flag"] = lambda: cancel["v"]
    cb = result_cb or (lambda *_: None)

    def target():
        try:
            result = export_ascii_video(**export_kwargs)
            cb("ok", result)
        except Exception as e:  # noqa: BLE001
            cb("error", e)

    t = threading.Thread(target=target, daemon=True)
    t.start()
    return t, (lambda: cancel.update(v=True))
