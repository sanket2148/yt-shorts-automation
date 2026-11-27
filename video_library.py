"""
video_library.py - Keeps every finished Short in its own folder.

    output/videos/2026-11-19_mortgage_cost/
        final_short.mp4   metadata.json   voice.mp3   captions.json
        thumbnail.jpg     upload.json (written after a real upload)

output/ itself keeps the latest working files; output/latest_video.txt points at the
newest folder.
"""

import os
import json
import shutil
import subprocess
from datetime import datetime

VIDEOS_DIR = os.path.join("output", "videos")
LATEST_POINTER = os.path.join("output", "latest_video.txt")
ARTIFACTS = ["final_short.mp4", "metadata.json", "voice.mp3", "captions.json"]


def _unique_folder(base: str) -> str:
    folder, n = base, 2
    while os.path.exists(folder):
        folder = f"{base}_{n}"
        n += 1
    return folder


def archive_video(work_dir: str = "output", ffmpeg_exe: str = None) -> str:
    """Copy the latest finished video and its inputs into output/videos/<date>_<theme>/."""
    meta_path = os.path.join(work_dir, "metadata.json")
    theme = "short"
    if os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            theme = json.load(f).get("theme_id", theme)

    folder = _unique_folder(os.path.join(VIDEOS_DIR, f"{datetime.now():%Y-%m-%d}_{theme}"))
    os.makedirs(folder)
    for name in ARTIFACTS:
        src = os.path.join(work_dir, name)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(folder, name))

    # Thumbnail preview (frame at 2s) for browsing the library
    video = os.path.join(folder, "final_short.mp4")
    if ffmpeg_exe and os.path.exists(video):
        subprocess.run([ffmpeg_exe, "-v", "error", "-y", "-ss", "2", "-i", video, "-frames:v", "1",
                        "-vf", "scale=540:-1", os.path.join(folder, "thumbnail.jpg")])

    write_upload_info(folder)
    with open(LATEST_POINTER, "w", encoding="utf-8") as f:
        f.write(folder)
    print(f"[library] Saved video to {folder}")
    return folder


def write_upload_info(folder: str):
    """Copy-paste sheet for a manual upload in YouTube Studio."""
    meta_path = os.path.join(folder, "metadata.json")
    if not os.path.exists(meta_path):
        return
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    tags = ", ".join(t.lstrip("#") for t in meta.get("tags", []))
    text = (
        "YOUTUBE STUDIO UPLOAD SHEET\n"
        "===========================\n"
        "1. studio.youtube.com -> Create -> Upload videos -> choose final_short.mp4 from this folder\n\n"
        f"TITLE (copy):\n{meta.get('title', '')}\n\n"
        f"DESCRIPTION (copy):\n{meta.get('description', '')}\n\n"
        f"TAGS (Show more -> Tags):\n{tags}\n\n"
        "SETTINGS:\n"
        "- Audience: No, it's not made for kids\n"
        "- Altered or synthetic content: Yes (the narration is an AI clone of your own voice)\n"
        "- Visibility: Unlisted first -> watch it on your phone -> then switch to Public\n"
    )
    with open(os.path.join(folder, "upload_info.txt"), "w", encoding="utf-8") as f:
        f.write(text)


def latest_folder() -> str:
    if os.path.exists(LATEST_POINTER):
        with open(LATEST_POINTER, "r", encoding="utf-8") as f:
            folder = f.read().strip()
        if os.path.isdir(folder):
            return folder
    return ""


def record_upload(folder: str, result: dict):
    """Store the YouTube upload result next to the video it belongs to."""
    if folder and os.path.isdir(folder):
        result = dict(result, uploaded_at=datetime.now().isoformat(timespec="seconds"))
        with open(os.path.join(folder, "upload.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(f"[library] Recorded upload in {folder}/upload.json")
