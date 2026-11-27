"""
3_render.py - YouTube Shorts Pipeline: Bloomberg/Apple Dark-Mode Financial Render
Renders 1080x1920 (9:16) 30fps MP4 (output/final_short.mp4) using FFmpeg & Matplotlib.
Upgrades:
- High-contrast Bloomberg/Apple dark-mode (#0B0F19) aesthetic
- Dynamic animated wealth charts (#10B981 emerald green vs. #EF4444 coral red)
- Big kinetic hook numbers & glassmorphic data cards
- ASS karaoke subtitles locked in the center-safe zone (avoids Shorts bottom & right UI overlays)
- High-fidelity voice.mp3 narration sync
"""

import os
import sys
import re
import json
import argparse
import subprocess
import tempfile
import numpy as np

# Configure matplotlib headless cache directory inside workspace/temp
os.environ["MPLCONFIGDIR"] = os.path.join(tempfile.gettempdir(), "mpl_shorts")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

import character as presenter
import video_library

# Presenter (Professor Hoot) placement: lower-left, above the YouTube Shorts bottom UI
CHAR_X, CHAR_Y = 40, 1140
# Caption baseline height above the bottom edge (MarginV): higher when the presenter is shown
CAPTION_MARGIN_V = 480
CAPTION_MARGIN_V_WITH_CHARACTER = 810

_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF"
    "\U0000FE0F\U0000200D\U000020E3\U0001F1E6-\U0001F1FF]+"
)


def strip_emoji(text: str) -> str:
    """Arial has no emoji glyphs, so they render as empty boxes; drop them from on-screen text."""
    return re.sub(r"\s{2,}", " ", _EMOJI_RE.sub("", str(text))).strip()


# Apply to every PIL text draw in this module (titles, badges, card labels).
_pil_draw_text = ImageDraw.ImageDraw.text


def _draw_text_no_emoji(self, xy, text, *args, **kwargs):
    return _pil_draw_text(self, xy, strip_emoji(text), *args, **kwargs)


ImageDraw.ImageDraw.text = _draw_text_no_emoji

def _first_font(*paths):
    return next((p for p in paths if os.path.exists(p)), "arial.ttf")


# Windows Arial, or on Linux (GitHub Actions) Liberation Sans, which has Arial's exact metrics
FONT_BOLD = _first_font("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT_REGULAR = _first_font("C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def get_font(size: int, bold: bool = True):
    font_file = FONT_BOLD if bold else FONT_REGULAR
    try:
        return ImageFont.truetype(font_file, size)
    except Exception:
        return ImageFont.load_default()


def render_animated_chart_clip(chart_data: dict, output_clip_path: str, duration_sec: float, fps: int = 30):
    """
    Renders an animated financial line/area chart using Matplotlib and FFmpeg.
    Progressively reveals lines/bars over 2.0s, then freezes for the remaining duration.
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    frames_dir = os.path.join(os.path.dirname(output_clip_path), "_chart_frames")
    os.makedirs(frames_dir, exist_ok=True)

    total_frames = int(duration_sec * fps)
    reveal_frames = min(60, total_frames // 2)

    chart_type = chart_data.get("type", "area")
    x_ticks = chart_data.get("x_ticks", list(range(len(chart_data.get("categories", [0, 1])))))
    series_list = chart_data.get("series", [])

    print(f"[3_render] Generating {reveal_frames} animated chart frames ({chart_data.get('title', 'Chart')})...")

    fig, ax = plt.subplots(figsize=(9.6, 5.8), dpi=100)
    fig.patch.set_facecolor("#0B0F19")

    # Find max Y for consistent scaling
    max_y = 1000
    for s in series_list:
        if s.get("values"):
            max_y = max(max_y, max(s["values"]))
    y_limit = max_y * 1.15

    for f_idx in range(reveal_frames):
        ax.clear()
        ax.set_facecolor("#0F172A")
        ax.grid(True, linestyle="--", alpha=0.25, color="#64748B")
        for spine in ax.spines.values():
            spine.set_color("#334155")

        progress = (f_idx + 1) / float(reveal_frames)

        if chart_type in ["area", "line"]:
            ax.set_xlim(min(x_ticks), max(x_ticks))
            ax.set_ylim(0, y_limit)
            
            # Interpolate values up to current progress
            visible_points = max(2, int(len(x_ticks) * progress))
            cur_x = x_ticks[:visible_points]

            for s in series_list:
                full_vals = s["values"]
                cur_y = full_vals[:visible_points]
                color = s.get("color", "#10B981")
                ax.plot(cur_x, cur_y, label=s["name"], color=color, linewidth=4, marker="o", markersize=6)
                if chart_type == "area" and color == "#10B981":
                    ax.fill_between(cur_x, cur_y, color=color, alpha=0.18)

        elif chart_type == "bar":
            categories = chart_data.get("categories", ["Scenario A", "Scenario B"])
            x_pos = np.arange(len(categories))
            bar_width = 0.35
            ax.set_ylim(0, y_limit)

            for idx, s in enumerate(series_list):
                full_vals = s["values"]
                cur_vals = [v * progress for v in full_vals]
                offset = (idx - 0.5) * bar_width
                ax.bar(x_pos + offset, cur_vals, width=bar_width, label=s["name"], color=s.get("color", "#10B981"), alpha=0.9)

            ax.set_xticks(x_pos)
            ax.set_xticklabels(categories, color="#94A3B8", fontsize=12, fontweight="bold")

        ax.set_title(chart_data.get("title", "Financial Growth Math"), color="#F8FAFC", fontsize=18, fontweight="bold", pad=12)
        ax.set_xlabel(chart_data.get("x_label", "Timeline"), color="#94A3B8", fontsize=12, fontweight="bold")
        ax.set_ylabel(chart_data.get("y_label", "Dollars ($)"), color="#94A3B8", fontsize=12, fontweight="bold")
        ax.tick_params(colors="#94A3B8", labelsize=11)
        ax.yaxis.set_major_formatter('${x:,.0f}')
        ax.legend(facecolor="#1E293B", edgecolor="#334155", labelcolor="#F8FAFC", fontsize=11, loc="upper left")

        plt.tight_layout()
        frame_file = os.path.join(frames_dir, f"frame_{f_idx:04d}.png")
        plt.savefig(frame_file, facecolor=fig.get_facecolor(), edgecolor="none")

    plt.close(fig)

    # Encode progressive reveal + hold frozen frame to output_clip_path
    last_frame = os.path.join(frames_dir, f"frame_{reveal_frames-1:04d}.png")
    hold_duration = max(0.1, duration_sec - (reveal_frames / fps))

    cmd = [
        ffmpeg_exe, "-y",
        "-framerate", str(fps),
        "-i", os.path.join(frames_dir, "frame_%04d.png"),
        "-loop", "1", "-t", str(hold_duration), "-i", last_frame,
        "-filter_complex", f"[0:v][1:v]concat=n=2:v=1:a=0[v];[v]format=yuv420p[vout]",
        "-map", "[vout]",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-t", str(duration_sec),
        output_clip_path
    ]
    subprocess.run(cmd, check=True, capture_output=True)

    # Cleanup temp frames
    for f in os.listdir(frames_dir):
        try:
            os.remove(os.path.join(frames_dir, f))
        except Exception:
            pass
    try:
        os.rmdir(frames_dir)
    except Exception:
        pass

    return output_clip_path


def create_hook_card(output_path: str, hook_number: str, hook_label: str, subtitle: str):
    """
    Renders an eye-popping Bloomberg-style dark card for the 3-second hook:
    Huge glowing numbers, pill badge, and subtle borders.
    """
    w, h = 960, 480
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Dark background card with emerald/amber gradient border
    box = [8, 8, w - 8, h - 8]
    draw.rounded_rectangle(box, radius=32, fill=(11, 15, 25, 245), outline=(16, 185, 129, 220), width=3)

    # Pill badge
    badge_box = [45, 36, 400, 86]
    draw.rounded_rectangle(badge_box, radius=14, fill=(16, 185, 129, 35), outline=(16, 185, 129, 200), width=2)
    font_badge = get_font(24, bold=True)
    draw.text((65, 48), "WEALTH MATH AUDIT", fill=(16, 185, 129, 255), font=font_badge)

    # Giant hook number
    font_giant = get_font(78, bold=True)
    # Determine color: if hook indicates loss or fees, use Coral Red, else Emerald
    is_loss = any(term in hook_label.lower() for term in ["lost", "erased", "penalty", "interest", "cost"])
    num_color = (239, 68, 68, 255) if is_loss else (16, 185, 129, 255)
    draw.text((45, 120), hook_number, fill=num_color, font=font_giant)

    # Hook label
    font_label = get_font(34, bold=True)
    draw.text((45, 235), hook_label.upper(), fill=(255, 255, 255, 255), font=font_label)

    # Subtitle / context
    font_sub = get_font(26, bold=False)
    draw.text((45, 310), subtitle[:55], fill=(203, 213, 225, 255), font=font_sub)

    # Bottom safe reminder
    font_micro = get_font(20, bold=False)
    draw.text((45, 400), "DETERMINISTIC COMPOUND MATH | VERIFIED SOURCE DATA", fill=(100, 116, 139, 255), font=font_micro)

    img.save(output_path)
    return output_path


def create_header_pill(output_path: str):
    """Creates top header pill located in the safe upper zone."""
    w, h = 960, 100
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    box = [5, 5, w - 5, h - 5]
    draw.rounded_rectangle(box, radius=22, fill=(15, 23, 42, 230), outline=(56, 189, 248, 160), width=2)

    badge_box = [25, 20, 292, 80]
    draw.rounded_rectangle(badge_box, radius=12, fill=(56, 189, 248, 40), outline=(56, 189, 248, 200), width=2)

    font_b = get_font(22, bold=True)
    font_t = get_font(24, bold=True)
    draw.text((45, 35), "PERSONAL FINANCE", fill=(56, 189, 248, 255), font=font_b)
    draw.text((315, 35), "WEALTH ACCUMULATION FORMULA", fill=(241, 245, 249, 240), font=font_t)

    img.save(output_path)
    return output_path


def create_takeaway_card(output_path: str, key_facts: list):
    """
    Renders the concluding summary breakdown card.
    """
    w, h = 960, 480
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    box = [8, 8, w - 8, h - 8]
    draw.rounded_rectangle(box, radius=32, fill=(11, 15, 25, 245), outline=(56, 189, 248, 200), width=3)

    font_b = get_font(20, bold=True)
    font_m = get_font(40, bold=True)
    font_d = get_font(24, bold=False)

    y_offset = 35
    colors = [(16, 185, 129), (239, 68, 68), (56, 189, 248)]

    for idx, fact in enumerate(key_facts[:3]):
        c = colors[idx % len(colors)]
        # Category indicator
        draw.text((45, y_offset), fact.get("badge", "METRIC"), fill=c, font=font_b)
        # Metric
        draw.text((45, y_offset + 30), fact.get("metric", "$0"), fill=(255, 255, 255), font=font_m)
        # Detail
        draw.text((45, y_offset + 85), fact.get("detail", "")[:48], fill=(203, 213, 225), font=font_d)
        y_offset += 140

    img.save(output_path)
    return output_path


def format_ass_time(seconds: float) -> str:
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    if cs >= 100:
        cs = 99
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"


def generate_safe_zone_ass(captions_path: str, ass_path: str, margin_v: int = CAPTION_MARGIN_V):
    """
    Builds ASS karaoke subtitles strictly locked in the center safe zone:
    - MarginV = 480 (Y ≈ 1400: safely above the bottom 380px YouTube Shorts UI and below center cards)
    - MarginL = 140, MarginR = 160 (safely inside the right-hand Shorts action buttons)
    - High contrast: Bold white font with Glowing Yellow active-word highlight and heavy dark outline.
    """
    with open(captions_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: FinanceKaraoke,Arial,72,&H00FFFFFF,&H0000FFFF,&H00000000,&HA0000000,-1,0,0,0,100,100,1,0,1,6,3,2,140,160,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    header = header.replace("{margin_v}", str(margin_v))

    dialogue_lines = []
    segments = data.get("segments", [])

    for seg in segments:
        words = seg.get("words", [])
        if not words:
            continue

        for i, target_word in enumerate(words):
            w_start = format_ass_time(target_word["start"])
            w_end = format_ass_time(target_word["end"])

            colored_parts = []
            for j, w in enumerate(words):
                w_text = strip_emoji(w["word"]).upper()
                if j == i:
                    # Active word in bright neon yellow + slightly scaled
                    colored_parts.append(f"{{\\c&H00FFFF&\\fscx112\\fscy112}}{w_text}{{\\c&HFFFFFF&\\fscx100\\fscy100}}")
                else:
                    colored_parts.append(w_text)

            line_text = " ".join(colored_parts)
            dialogue_lines.append(f"Dialogue: 0,{w_start},{w_end},FinanceKaraoke,,0,0,0,,{line_text}")

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(dialogue_lines) + "\n")

    print(f"[3_render] Generated center-safe ASS subtitles: {ass_path} ({len(dialogue_lines)} events)")
    return ass_path


def render_short(
    metadata_path: str = "output/metadata.json",
    audio_path: str = "output/voice.mp3",
    captions_path: str = "output/captions.json",
    output_video: str = "output/final_short.mp4",
    with_character: bool = True
):
    print("[3_render] Starting Bloomberg/Apple Dark-Mode Financial Video Render...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    out_dir = os.path.dirname(output_video) or "output"
    os.makedirs(out_dir, exist_ok=True)

    with open(metadata_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    with open(captions_path, "r", encoding="utf-8") as f:
        captions = json.load(f)

    audio_dur = captions.get("total_duration", 42.0)
    video_dur = round(audio_dur + 0.6, 2)
    print(f"[3_render] Video duration: {video_dur}s (Audio: {audio_dur}s)")

    # 1. Generate top header pill
    header_path = os.path.join(out_dir, "card_header.png")
    create_header_pill(header_path)

    # 2. Generate Hook Card (active t=0.5 to t=11.5)
    hook_card_path = os.path.join(out_dir, "card_hook.png")
    create_hook_card(
        hook_card_path,
        hook_number=meta.get("hook_number", "$100,000"),
        hook_label=meta.get("hook_label", "FINANCIAL WEALTH MATH"),
        subtitle=meta.get("title", "")
    )

    # 3. Generate Animated Chart Clip (active t=12.0 to t=27.5)
    chart_clip_path = os.path.join(out_dir, "chart_animated.mp4")
    chart_dur = 15.5
    render_animated_chart_clip(meta["chart_data"], chart_clip_path, duration_sec=chart_dur)

    # 4. Generate Takeaway Card (active t=28.0 to t=video_dur)
    takeaway_card_path = os.path.join(out_dir, "card_takeaway.png")
    create_takeaway_card(takeaway_card_path, meta.get("key_facts", []))

    # 5. Generate safe-zone ASS subtitles
    ass_path = os.path.join(out_dir, "captions.ass")
    generate_safe_zone_ass(captions_path, ass_path,
                           CAPTION_MARGIN_V_WITH_CHARACTER if with_character else CAPTION_MARGIN_V)

    # 6. Presenter animation track (beak synced to voice loudness, blinks)
    char_track = None
    if with_character:
        char_track = presenter.build_animation_track(ffmpeg_exe, audio_path, video_dur, out_dir)

    escaped_ass = ass_path.replace("\\", "/").replace(":", "\\:")

    # Timing intervals
    t_hook_in, t_hook_out = 0.5, 11.5
    t_chart_in, t_chart_out = 12.0, 27.5
    t_takeaway_in, t_takeaway_out = 28.0, video_dur

    filter_graph = [
        # Base background: deep slate/navy rotating radial dark-mode
        f"[0:v]format=yuv420p[bg];",
        # Overlay top header pill permanently at y=160
        f"[bg][1:v]overlay=60:160:format=auto[v1];",
        # Overlay Big Hook Card from t=0.5 to 11.5 at y=360
        f"[v1][2:v]overlay=60:360:enable='between(t,{t_hook_in},{t_hook_out})':format=auto[v2];",
        # Overlay Animated Chart Clip from t=12.0 to 27.5 at y=360
        f"[v2][3:v]overlay=60:360:enable='between(t,{t_chart_in},{t_chart_out})':format=auto[v3];",
        # Overlay Takeaway Breakdown Card from t=28.0 to end at y=360
        f"[v3][4:v]overlay=60:360:enable='between(t,{t_takeaway_in},{t_takeaway_out})':format=auto[v4];",
        # Top emerald progress bar (height=10px, color=#10B981)
        # Presenter with a gentle idle bob (or pass-through when disabled)
        (f"[6:v]fps=30,format=rgba[char];[v4][char]overlay=x={CHAR_X}:y='{CHAR_Y}+6*sin(2*PI*0.55*t)':eval=frame:format=auto:eof_action=repeat[v4c];"
         if with_character else "[v4]null[v4c];"),
        f"[v4c]drawbox=x=0:y=0:w='min(1080,1080*(t/{video_dur}))':h=10:color=#10B981@1.0:t=fill[v5];",
        # Center-safe kinetic ASS subtitles
        f"[v5]ass='{escaped_ass}'[vout]"
    ]

    cmd = [
        ffmpeg_exe, "-y",
        # Input 0: procedural dark-mode animated background
        "-f", "lavfi",
        "-i", f"gradients=s=1080x1920:r=30:c0=0x0B0F19:c1=0x111827:c2=0x0F172A:c3=0x1E1B4B:nb_colors=4:type=radial:speed=0.006:d={video_dur}",
        # Input 1: header pill
        "-loop", "1", "-t", str(video_dur), "-i", header_path,
        # Input 2: hook card
        "-loop", "1", "-t", str(video_dur), "-i", hook_card_path,
        # Input 3: animated chart clip
        "-itsoffset", str(t_chart_in), "-i", chart_clip_path,
        # Input 4: takeaway card
        "-loop", "1", "-t", str(video_dur), "-i", takeaway_card_path,
        # Input 5: voice audio
        "-i", audio_path,
        # Input 6: presenter pose track (concat list of PNG poses)
        *(["-f", "concat", "-safe", "0", "-i", char_track] if with_character else []),
        "-filter_complex", "".join(filter_graph),
        "-map", "[vout]",
        "-map", "5:a",
        "-c:v", "libx264",
        "-preset", "faster",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", str(video_dur),
        output_video
    ]

    print("[3_render] Executing FFmpeg master render composite...")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"[3_render] Error: FFmpeg exited with code {proc.returncode}")
        print(proc.stderr[-800:])
        raise RuntimeError("FFmpeg video rendering failed")

    file_size_mb = os.path.getsize(output_video) / (1024 * 1024)
    print(f"\n[3_render] Success! Rendered Bloomberg/Apple Style Financial Short:")
    print(f"  File: {output_video}")
    print(f"  Resolution: 1080x1920 (9:16 vertical)")
    print(f"  Duration: {video_dur}s @ 30fps")
    print(f"  Size: {file_size_mb:.2f} MB")
    return output_video


def main():
    parser = argparse.ArgumentParser(description="Step 3: Render Bloomberg/Apple Dark-Mode Financial Short")
    parser.add_argument("--metadata", type=str, default="output/metadata.json", help="Path to metadata.json")
    parser.add_argument("--audio", type=str, default="output/voice.mp3", help="Path to voice.mp3")
    parser.add_argument("--captions", type=str, default="output/captions.json", help="Path to captions.json")
    parser.add_argument("--output", type=str, default="output/final_short.mp4", help="Path to final output MP4")
    parser.add_argument("--no-archive", action="store_true", help="Don't save a copy to output/videos/<date>_<theme>/")
    parser.add_argument("--no-character", action="store_true", help="Render without the Professor Hoot presenter")
    args = parser.parse_args()

    for p, name in [(args.metadata, "metadata"), (args.audio, "audio"), (args.captions, "captions")]:
        if not os.path.exists(p):
            print(f"[3_render] Error: required input '{p}' ({name}) not found. Run earlier pipeline steps first!")
            sys.exit(1)

    render_short(
        metadata_path=args.metadata,
        audio_path=args.audio,
        captions_path=args.captions,
        output_video=args.output,
        with_character=not args.no_character
    )

    # Save each finished video in its own folder (only for the standard output location)
    if not args.no_archive and os.path.abspath(os.path.dirname(args.output)) == os.path.abspath("output"):
        video_library.archive_video("output", imageio_ffmpeg.get_ffmpeg_exe())


if __name__ == "__main__":
    main()
