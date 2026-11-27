"""
character.py - "Professor Hoot", the channel's animated owl presenter.

Draws an original cartoon owl (mortarboard, gold glasses, emerald bow tie) with PIL in
6 poses: beak closed / half / open  x  eyes open / blinking. 3_render.py then builds a
lightweight animation track from the narration audio:
  * beak opens with voice loudness (per video frame)
  * blinks every few seconds
  * gentle idle bob (applied in the FFmpeg overlay)

Usage:
    python character.py            # writes assets/character/*.png + preview
"""

import os
import random
import subprocess

import numpy as np
from PIL import Image, ImageDraw

ASSET_DIR = os.path.join("assets", "character")
W, H = 360, 400       # final pose size (px)
SS = 4                # supersampling factor for smooth edges
MOUTH_GAPS = (0, 11, 22)  # beak opening (px) for closed / half / open

# Palette
OUTLINE = (42, 26, 14, 255)
FEATHER = (124, 90, 58, 255)
WING = (94, 65, 41, 255)
BELLY = (234, 215, 183, 255)
FACE = (243, 227, 203, 255)
EYE_WHITE = (255, 255, 255, 255)
PUPIL = (31, 41, 55, 255)
GOLD = (245, 183, 0, 255)
BEAK = (245, 158, 11, 255)
BEAK_DARK = (180, 83, 9, 255)
MOUTH = (127, 29, 29, 255)
EMERALD = (16, 185, 129, 255)
EMERALD_DARK = (4, 120, 87, 255)
CAP = (17, 24, 39, 255)


def _s(*coords):
    """Scale final-unit coordinates to the supersampled canvas."""
    return [c * SS for c in coords]


def _ellipse_with_outline(d, box, fill, width=4):
    x0, y0, x1, y1 = box
    d.ellipse(_s(x0 - width, y0 - width, x1 + width, y1 + width), fill=OUTLINE)
    return lambda: d.ellipse(_s(*box), fill=fill)


def _poly(d, pts, fill, outline=OUTLINE, width=3):
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill, outline=outline, width=width * SS)


def draw_pose(mouth: int = 0, blink: bool = False, scale: float = 1.0) -> Image.Image:
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # --- Silhouette: outline pass for all body parts, then fill pass (seamless union)
    parts = [
        ((40, 215, 102, 345), WING),     # left wing
        ((258, 215, 320, 345), WING),    # right wing
        ((60, 130, 300, 390), FEATHER),  # body
        ((65, 52, 295, 240), FEATHER),   # head
    ]
    fills = [_ellipse_with_outline(d, box, col) for box, col in parts]
    # feet (behind body outline)
    for fx in (140, 190):
        d.ellipse(_s(fx - 3, 377, fx + 33, 401), fill=OUTLINE)
        d.ellipse(_s(fx, 380, fx + 30, 398), fill=BEAK)
    for f in fills:
        f()

    # wing feather lines
    for x0, sign in ((71, 1), (289, -1)):
        for k in range(3):
            y = 255 + k * 25
            d.arc(_s(x0 - 18, y, x0 + 18, y + 30), 200 if sign > 0 else -20, 340 if sign > 0 else 160,
                  fill=OUTLINE, width=3 * SS)

    # belly with scalloped feathers
    d.ellipse(_s(108, 242, 252, 382), fill=BELLY)
    for row, y in enumerate(range(270, 370, 22)):
        offset = 0 if row % 2 == 0 else 12
        for x in range(122 + offset, 240, 24):
            d.arc(_s(x - 10, y - 8, x + 10, y + 8), 20, 160, fill=(200, 170, 130, 255), width=3 * SS)

    # face discs
    for cx in (135, 225):
        d.ellipse(_s(cx - 54, 86, cx + 54, 194), fill=FACE)

    # eyes
    for cx in (135, 225):
        cy = 140
        if blink:
            d.arc(_s(cx - 28, cy - 18, cx + 28, cy + 18), 10, 170, fill=OUTLINE, width=5 * SS)
        else:
            d.ellipse(_s(cx - 36, cy - 36, cx + 36, cy + 36), fill=EYE_WHITE, outline=OUTLINE, width=3 * SS)
            px = cx + (5 if cx < 180 else -5)  # slightly cross-eyed toward viewer = friendly
            d.ellipse(_s(px - 19, cy - 15, px + 19, cy + 23), fill=PUPIL)
            d.ellipse(_s(px - 11, cy - 9, px - 1, cy + 1), fill=EYE_WHITE)

    # eyebrows (friendly, slightly raised)
    d.arc(_s(95, 80, 170, 120), 200, 320, fill=OUTLINE, width=5 * SS)
    d.arc(_s(190, 80, 265, 120), 220, 340, fill=OUTLINE, width=5 * SS)

    # gold round glasses + bridge
    for cx in (135, 225):
        d.ellipse(_s(cx - 45, 95, cx + 45, 185), outline=GOLD, width=7 * SS)
    d.arc(_s(170, 128, 190, 148), 200, 340, fill=GOLD, width=6 * SS)

    # beak / mouth
    gap = MOUTH_GAPS[mouth]
    if gap:
        d.ellipse(_s(162, 186, 198, 198 + gap * 1.45), fill=MOUTH, outline=OUTLINE, width=2 * SS)
        d.ellipse(_s(171, 196 + gap * 0.8, 189, 198 + gap * 1.3), fill=(220, 90, 90, 255))  # tongue
        _poly(d, [(167, 194 + gap), (193, 194 + gap), (180, 211 + gap)], BEAK)  # lower beak
    else:
        _poly(d, [(170, 196), (190, 196), (180, 214)], BEAK_DARK)
    _poly(d, [(162, 176), (198, 176), (180, 203)], BEAK)  # upper beak

    # emerald bow tie
    _poly(d, [(180, 262), (143, 243), (143, 281)], EMERALD, EMERALD_DARK)
    _poly(d, [(180, 262), (217, 243), (217, 281)], EMERALD, EMERALD_DARK)
    d.ellipse(_s(170, 252, 190, 272), fill=EMERALD_DARK)

    # mortarboard cap with emerald tassel
    _poly(d, [(122, 62), (238, 62), (232, 84), (128, 84)], CAP)
    _poly(d, [(180, 10), (304, 42), (180, 74), (56, 42)], CAP)
    d.line(_s(180, 42, 278, 50), fill=EMERALD, width=4 * SS)
    d.line(_s(278, 50, 278, 96), fill=EMERALD, width=4 * SS)
    d.ellipse(_s(270, 92, 286, 112), fill=EMERALD, outline=EMERALD_DARK, width=2 * SS)
    d.ellipse(_s(172, 36, 188, 48), fill=EMERALD)

    return img.resize((int(W * scale), int(H * scale)), Image.LANCZOS)


def pose_path(mouth: int, blink: bool, asset_dir: str = ASSET_DIR) -> str:
    return os.path.join(asset_dir, f"hoot_m{mouth}_{'blink' if blink else 'open'}.png")


def build_character_assets(asset_dir: str = ASSET_DIR) -> dict:
    """Draw all 6 poses (cached). Returns {(mouth, blink): path}."""
    os.makedirs(asset_dir, exist_ok=True)
    poses = {}
    for mouth in range(len(MOUTH_GAPS)):
        for blink in (False, True):
            path = pose_path(mouth, blink, asset_dir)
            if not os.path.exists(path) or os.path.getmtime(path) < os.path.getmtime(__file__):
                draw_pose(mouth, blink).save(path)
            poses[(mouth, blink)] = path
    return poses


def audio_levels(ffmpeg_exe: str, audio_path: str, fps: int = 30) -> np.ndarray:
    """Per-video-frame loudness of the narration, normalised to 0..1."""
    sr = 16000
    raw = subprocess.run(
        [ffmpeg_exe, "-v", "error", "-i", audio_path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    y = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    hop = sr // fps
    n = len(y) // hop
    rms = np.sqrt(np.mean(y[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    lo, hi = np.percentile(db, 20), np.percentile(db, 97)
    return np.clip((db - lo) / max(hi - lo, 1e-6), 0, 1)


def build_animation_track(ffmpeg_exe: str, audio_path: str, duration: float, out_dir: str,
                          fps: int = 30, seed: int = 7) -> str:
    """
    Writes an FFmpeg concat list that plays the right pose for every frame.
    Returns the path of the list (use with: -f concat -safe 0 -i <list>).
    """
    poses = build_character_assets()
    levels = audio_levels(ffmpeg_exe, audio_path, fps)
    n_frames = int(round(duration * fps))

    # Beak state from loudness, with light smoothing so it doesn't flicker
    states = []
    for i in range(n_frames):
        lv = levels[i] if i < len(levels) else 0.0
        st = 2 if lv > 0.62 else 1 if lv > 0.30 else 0
        states.append(st)
    for i in range(1, n_frames - 1):  # remove single-frame spikes
        if states[i - 1] == states[i + 1] != states[i]:
            states[i] = states[i - 1]

    # Blinks: 4 frames every 2.5-4.5s
    rng = random.Random(seed)
    blink = [False] * n_frames
    t = rng.uniform(1.5, 3.0)
    while t < duration:
        start = int(t * fps)
        for k in range(start, min(start + 4, n_frames)):
            blink[k] = True
        t += rng.uniform(2.5, 4.5)

    # Collapse identical consecutive frames into timed entries
    entries = []
    for i in range(n_frames):
        key = (states[i], blink[i])
        if entries and entries[-1][0] == key:
            entries[-1][1] += 1
        else:
            entries.append([key, 1])

    list_path = os.path.join(out_dir, "character_track.txt")
    with open(list_path, "w", encoding="utf-8") as f:
        f.write("ffconcat version 1.0\n")
        for key, count in entries:
            p = os.path.abspath(poses[key]).replace("\\", "/")
            f.write(f"file '{p}'\nduration {count / fps:.5f}\n")
        # concat demuxer quirk: repeat the last file so its duration is honoured
        f.write(f"file '{os.path.abspath(poses[entries[-1][0]]).replace(chr(92), '/')}'\n")
    talk = sum(1 for s in states if s > 0) / max(n_frames, 1)
    print(f"[character] Animation track: {len(entries)} pose changes, beak moving {talk:.0%} of the time")
    return list_path


if __name__ == "__main__":
    poses = build_character_assets()
    sheet = Image.new("RGBA", (W * 3 + 40, H * 2 + 30), (11, 15, 25, 255))
    for (mouth, blink), path in poses.items():
        sheet.paste(Image.open(path), (10 + mouth * (W + 10), 10 + int(blink) * (H + 10)), Image.open(path))
    sheet.save(os.path.join(ASSET_DIR, "preview_sheet.png"))
    print(f"Wrote {len(poses)} poses + preview to {ASSET_DIR}")
