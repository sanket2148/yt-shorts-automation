"""
render_edge.py - Render output/remotion_edge.mp4 with Remotion.

    python remotion_short/render_edge.py

Reads output/metadata.json + output/voice.mp3, passes them to the
ShortVideoEdge composition, and runs the Remotion CLI.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # .../remotion_short
PROJECT_ROOT = HERE.parent                      # .../yt-shorts-automation
OUTPUT_DIR = PROJECT_ROOT / "output"
META = OUTPUT_DIR / "metadata.json"
VOICE = OUTPUT_DIR / "voice.mp3"
OUT_MP4 = OUTPUT_DIR / "remotion_edge.mp4"
FFMPEG = PROJECT_ROOT / "vendor" / "bin" / "ffmpeg.exe"
REMOTION = HERE / "node_modules" / ".bin" / ("remotion.cmd" if sys.platform == "win32" else "remotion")

_EMOJI = re.compile("[\U0001F000-\U0001FFFF☀-➿️]")


def audio_seconds(path: Path) -> float:
    """Duration via ffmpeg's stderr (no ffprobe in vendor/bin)."""
    exe = str(FFMPEG) if FFMPEG.exists() else "ffmpeg"
    r = subprocess.run([exe, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    if not m:
        raise RuntimeError(f"Could not read duration of {path}")
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)


def main() -> int:
    if not REMOTION.exists():
        sys.stderr.write(f"[error] Remotion CLI not found at {REMOTION}. Run: npm install (in remotion_short)\n")
        return 1

    meta = json.loads(META.read_text(encoding="utf-8")) if META.exists() else {}
    hook = meta.get("hook") or " ".join(x for x in (meta.get("hook_number"), meta.get("hook_label")) if x) or "HOOK"

    has_voice = VOICE.exists()
    if has_voice:
        (HERE / "public").mkdir(exist_ok=True)
        shutil.copy2(VOICE, HERE / "public" / "voice.mp3")
    duration = audio_seconds(VOICE) + 0.5 if has_voice else 30.0

    props = {
        "title": _EMOJI.sub("", meta.get("title", "TITLE")).strip(),
        "hook": _EMOJI.sub("", hook).strip(),
        "durationSec": round(duration, 2),
        "hasVoice": has_voice,
    }
    props_file = HERE / "props.json"
    props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")

    cmd = [str(REMOTION), "render", "src/index.ts", "ShortVideoEdge", str(OUT_MP4),
           f"--props={props_file}", "--concurrency=1", "--log=info"]
    print("[remotion] Running:", " ".join(cmd))
    result = subprocess.run(cmd, cwd=HERE, shell=(sys.platform == "win32"))
    if result.returncode != 0:
        sys.stderr.write("[error] Remotion render failed\n")
        return result.returncode
    print(f"[remotion] Video created -> {OUT_MP4}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
