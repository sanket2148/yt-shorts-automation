"""
render_talltale.py - Step 3 (Tall Tale): render the Sam vs Jo 3D video with the cloned voice.

Needs: make_story.py (talltale/script.json), 2_voice.py (output/voice.mp3 + output/captions.json),
Node 22+, Google Chrome, ffmpeg/ffprobe on PATH.

  python render_talltale.py                 full render -> output/final_short.mp4 -> output/videos/<date>_<theme>/
  python render_talltale.py --sheet-only    timings + a contact sheet only (quick visual check, no video)

Speed/quality knobs (env): TT_FPS (default 24), TT_QS (default '&res=0.6&aa=0&shadow=1024').
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

import video_library

PROJECT = "talltale"
NODE = os.environ.get("NODE", "node")


def run(cmd, env=None, check_text=None):
    print(f"[talltale] $ {' '.join(cmd)}", flush=True)
    p = subprocess.run(cmd, cwd=PROJECT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    print(out[-4000:], flush=True)
    if p.returncode != 0 or (check_text and check_text in out):
        raise SystemExit(f"[talltale] step failed: {' '.join(cmd)}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="output/voice.mp3")
    ap.add_argument("--sheet-only", action="store_true")
    a = ap.parse_args()

    env = dict(os.environ, SOFTWARE_GL=os.environ.get("SOFTWARE_GL", "1"),
               QS=os.environ.get("TT_QS", "&res=0.6&aa=0&shadow=1024"), FPS=os.environ.get("TT_FPS", "24"))
    os.makedirs(os.path.join(PROJECT, "data"), exist_ok=True)
    t0 = time.time()

    # 1. word + line timings from the cloned narration (Whisper), so every cut lands on its line
    run([sys.executable, "tools/words.py", ".", "--audio", os.path.abspath(a.voice)])
    # 2. boot the film in headless Chrome and draw every quarter second: any error stops here
    run([NODE, "tools/capture.mjs", "check"], env, check_text="CHECK FAILED")
    if a.sheet_only:
        run([NODE, "tools/capture.mjs", "sheet", "review/all.jpg", "0.5"], env)
        print(f"[talltale] contact sheet: {PROJECT}/review/all.jpg")
        return
    # 3. sound: effects on their cues + music bed under the voice
    run([NODE, "tools/capture.mjs", "cues"], env)
    run([sys.executable, "tools/mix.py", "."])
    # 4. the film, frame by frame
    run([NODE, "tools/capture.mjs", "video", "renders/final.mp4"], env)

    shutil.copy2(os.path.join(PROJECT, "renders", "final.mp4"), os.path.join("output", "final_short.mp4"))
    ffmpeg = shutil.which("ffmpeg") or os.environ.get("IMAGEIO_FFMPEG_EXE")
    folder = video_library.archive_video("output", ffmpeg)
    print(f"[talltale] done in {(time.time() - t0) / 60:.1f} min -> {folder}")


if __name__ == "__main__":
    main()
