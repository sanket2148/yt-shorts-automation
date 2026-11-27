"""
branding.py - Channel profile icon + banner featuring Professor Hoot.

    python branding.py   ->  assets/branding/profile_icon.png   (800x800, YouTube crops to a circle)
                             assets/branding/channel_banner.png (2560x1440, text kept in the
                                                                  1546x423 safe area visible on all devices)
                             assets/branding/preview.png        (how they look on phone/TV crops)
"""

import os
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import character

OUT = os.path.join("assets", "branding")
NAVY = (11, 15, 25)
NAVY_2 = (30, 27, 75)
EMERALD = (16, 185, 129)
EMERALD_SOFT = (16, 185, 129, 60)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
GOLD = (245, 183, 0)

FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"
FONT_BLACK = "C:/Windows/Fonts/ariblk.ttf"


def font(size, black=False):
    for f in ([FONT_BLACK] if black else []) + [FONT_BOLD]:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def radial_bg(w, h, inner=NAVY_2, outer=NAVY, cx=0.5, cy=0.45):
    """Soft radial gradient background."""
    small = Image.new("RGB", (w // 8, h // 8))
    px = small.load()
    sw, sh = small.size
    maxd = math.hypot(max(cx, 1 - cx) * sw, max(cy, 1 - cy) * sh)
    for y in range(sh):
        for x in range(sw):
            t = min(math.hypot(x - cx * sw, y - cy * sh) / maxd, 1.0) ** 0.9
            px[x, y] = tuple(int(inner[i] * (1 - t) + outer[i] * t) for i in range(3))
    return small.resize((w, h), Image.BICUBIC).convert("RGBA")


def glow_circle(size, radius, color, blur):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = size // 2
    d.ellipse((c - radius, c - radius, c + radius, c + radius), fill=color)
    return layer.filter(ImageFilter.GaussianBlur(blur))


def make_profile_icon(path):
    S = 800
    img = radial_bg(S, S, inner=(24, 40, 60), outer=NAVY, cy=0.42)
    img.alpha_composite(glow_circle(S, 300, (16, 185, 129, 70), 60))
    d = ImageDraw.Draw(img)
    # emerald ring inside YouTube's circular crop
    d.ellipse((22, 22, S - 22, S - 22), outline=EMERALD, width=18)
    # Hoot, head and body, centred (crop the feet off so the face is large)
    hoot = character.draw_pose(mouth=0, blink=False, scale=2.3)
    hoot = hoot.crop((0, 0, hoot.width, int(hoot.height * 0.93)))
    img.alpha_composite(hoot, ((S - hoot.width) // 2, 70))
    img.convert("RGB").save(path, quality=95)


def make_banner(path, title, subtitle):
    W, H = 2560, 1440
    img = radial_bg(W, H, inner=(26, 34, 70), outer=NAVY, cx=0.5, cy=0.5)
    d = ImageDraw.Draw(img)

    # Subtle data grid (drawn on its own layer so the alpha actually blends)
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 80):
        gd.line((x, 0, x, H), fill=(148, 163, 184, 22), width=2)
    for y in range(0, H, 80):
        gd.line((0, y, W, y), fill=(148, 163, 184, 22), width=2)
    img.alpha_composite(grid)

    # Exponential growth curve across the banner (emerald, with glow)
    curve = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(curve)
    pts = [(x, int(1180 - 620 * ((math.exp(3.2 * x / W) - 1) / (math.exp(3.2) - 1)))) for x in range(0, W + 1, 16)]
    cd.polygon(pts + [(W, H), (0, H)], fill=(16, 185, 129, 28))
    cd.line(pts, fill=(16, 185, 129, 255), width=10, joint="curve")
    glow = curve.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(glow)
    img.alpha_composite(curve)

    # Safe area (visible on every device): x 507-2053, y 508-931
    sx0, sy0, sx1, sy1 = 507, 508, 2053, 931
    hoot = character.draw_pose(mouth=1, blink=False, scale=1.0)  # 360x400, mid-sentence
    img.alpha_composite(hoot, (sx0 + 10, sy0 + 12))

    d = ImageDraw.Draw(img)
    tx = sx0 + 420
    f_title = font(96, black=True)
    while d.textlength(title, font=f_title) > sx1 - tx - 10 and f_title.size > 50:
        f_title = font(f_title.size - 4, black=True)
    d.text((tx, sy0 + 80), title, font=f_title, fill=WHITE)
    # emerald accent bar
    d.rounded_rectangle((tx, sy0 + 80 + f_title.size + 28, tx + 160, sy0 + 80 + f_title.size + 40), 6, fill=EMERALD)
    f_sub = font(46)
    d.text((tx, sy0 + 80 + f_title.size + 70), subtitle, font=f_sub, fill=MUTED)
    f_tag = font(40)
    d.text((tx, sy0 + 80 + f_title.size + 140), "New Shorts every day", font=f_tag, fill=EMERALD)

    img.convert("RGB").save(path, quality=95)
    return (sx0, sy0, sx1, sy1)


def make_preview(icon_path, banner_path, safe, out):
    """Side-by-side preview: circular icon crop, full banner (TV), and the phone/desktop safe crop."""
    icon = Image.open(icon_path).resize((300, 300))
    mask = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 299, 299), fill=255)
    banner = Image.open(banner_path)
    tv = banner.resize((640, 360))
    phone = banner.crop(safe).resize((640, int(640 * (safe[3] - safe[1]) / (safe[2] - safe[0]))))
    sheet = Image.new("RGB", (1340, 440), (40, 40, 40))
    sheet.paste(icon, (20, 70), mask)
    sheet.paste(tv, (340, 20))
    sheet.paste(phone, (340 + 0, 20 + 360 + 10)) if False else None
    sheet2 = Image.new("RGB", (1340, 440 + phone.height + 20), (40, 40, 40))
    sheet2.paste(sheet, (0, 0))
    sheet2.paste(phone, (340, 440))
    d = ImageDraw.Draw(sheet2)
    f = font(20)
    d.text((20, 390), "Profile icon (circle crop)", font=f, fill=(220, 220, 220))
    d.text((990, 30), "Banner: full (TV)", font=f, fill=(220, 220, 220))
    d.text((990, 450), "Banner: phone/desktop\n(safe area)", font=f, fill=(220, 220, 220))
    sheet2.save(out)


if __name__ == "__main__":
    import sys
    os.makedirs(OUT, exist_ok=True)
    title = sys.argv[1] if len(sys.argv) > 1 else "MONEY MATH IN 60 SECONDS"
    subtitle = sys.argv[2] if len(sys.argv) > 2 else "Exact numbers. Real sources. Smarter money."
    icon = os.path.join(OUT, "profile_icon.png")
    banner = os.path.join(OUT, "channel_banner.png")
    make_profile_icon(icon)
    safe = make_banner(banner, title, subtitle)
    make_preview(icon, banner, safe, os.path.join(OUT, "preview.png"))
    print(f"Wrote {icon}, {banner} and preview.png")
