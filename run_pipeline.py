"""
run_pipeline.py - Master Pipeline Runner: Personal Finance YouTube Shorts
Orchestrates Steps 1 through 4 sequentially:
  Step 1: 1_research.py (RSS Feeds + Deterministic Math)
  Step 2: 2_voice.py (F5-TTS cloned voice, Edge-TTS fallback, faster-whisper timestamps)
  Step 3: 3_render.py (Bloomberg/Apple Dark-Mode Render & Animated Charts)
  Step 4: 4_upload.py (YouTube Data API v3 Unlisted Upload)
"""

import os
import sys
import time
import argparse
import subprocess
from datetime import datetime

PYTHON_EXE = os.path.join(".venv", "Scripts", "python.exe")
if not os.path.exists(PYTHON_EXE):
    PYTHON_EXE = sys.executable


def print_banner(step_num: int, title: str):
    print("\n" + "="*70)
    print(f" [STEP {step_num}/4] {title.upper()}")
    print("="*70)


def run_command(cmd: list, step_name: str):
    start_t = time.time()
    print(f"--> Running: {' '.join(cmd)}")
    proc = subprocess.run(cmd)
    dur = time.time() - start_t
    if proc.returncode != 0:
        print(f"\n[PIPELINE ERROR] {step_name} failed with exit code {proc.returncode} ({dur:.1f}s)")
        sys.exit(proc.returncode)
    print(f"--> [DONE] {step_name} finished in {dur:.1f}s")
    return dur


def main():
    parser = argparse.ArgumentParser(description="Master Pipeline Runner for Personal Finance YouTube Shorts")
    parser.add_argument("--dry-run", action="store_true", help="Run Steps 1 to 3 and simulate Step 4 without uploading")
    parser.add_argument("--skip-upload", action="store_true", help="Skip Step 4 completely")
    parser.add_argument("--theme", type=str, default=None, help="Theme override: fee_drag, mortgage_cost, compound_early, inflation_trap, sp500_millionaire")
    parser.add_argument("--voice-engine", choices=["auto", "f5", "edge"], default="auto",
                        help="auto = clone your voice with F5-TTS, fall back to Edge-TTS on failure")
    parser.add_argument("--nfe-step", type=int, default=32, help="F5-TTS quality steps (32 best, 16 ~2x faster)")
    parser.add_argument("--voice", type=str, default="en-US-ChristopherNeural", help="Edge-TTS fallback voice")
    parser.add_argument("--step", type=int, choices=[1, 2, 3, 4], default=None, help="Run only an individual step")
    args = parser.parse_args()

    overall_start = time.time()
    os.makedirs("output", exist_ok=True)

    print("\n" + "#"*70)
    print(" 🚀 PERSONAL FINANCE & WEALTH MATH: YOUTUBE SHORTS PIPELINE")
    print(f" Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f" Mode: {'DRY-RUN (Upload Simulated)' if args.dry_run else ('SKIP-UPLOAD' if args.skip_upload else 'PRODUCTION')}")
    print("#"*70)

    # STEP 1: Research & Financial Math
    if args.step is None or args.step == 1:
        print_banner(1, "Personal Finance Research & Deterministic Math")
        cmd_1 = [PYTHON_EXE, "1_research.py"]
        if args.theme:
            cmd_1.extend(["--theme", args.theme])
        run_command(cmd_1, "Step 1 (Research & Math)")

    # STEP 2: Voice Narration & Subtitle Timestamps
    if args.step is None or args.step == 2:
        print_banner(2, "Cloned Voice Narration (F5-TTS) & Caption Timestamps")
        cmd_2 = [PYTHON_EXE, "2_voice.py", "--engine", args.voice_engine,
                 "--voice", args.voice, "--nfe-step", str(args.nfe_step)]
        run_command(cmd_2, "Step 2 (Voice Synthesis)")

    # STEP 3: Video Rendering with Animated Charts & Kinetic Captions
    if args.step is None or args.step == 3:
        print_banner(3, "Bloomberg/Apple Dark-Mode 1080x1920 Video Render")
        cmd_3 = [PYTHON_EXE, "3_render.py"]
        run_command(cmd_3, "Step 3 (Video Rendering)")

    # STEP 4: YouTube Data API v3 Unlisted Upload
    if (args.step is None or args.step == 4) and not args.skip_upload:
        print_banner(4, "YouTube Data API v3 Unlisted Upload")
        cmd_4 = [PYTHON_EXE, "4_upload.py"]
        if args.dry_run:
            cmd_4.append("--dry-run")
        run_command(cmd_4, "Step 4 (YouTube Upload)")
    elif args.skip_upload:
        print("\n--> Step 4 skipped via --skip-upload flag.")

    total_dur = time.time() - overall_start
    print("\n" + "#"*70)
    print(" 🎉 PIPELINE EXECUTION COMPLETE!")
    print(f" Total runtime: {total_dur:.1f}s")
    print(" Generated Artifacts:")
    print(f"  - Metadata:  output/metadata.json")
    print(f"  - Voice:     output/voice.mp3")
    print(f"  - Captions:  output/captions.json")
    print(f"  - Video:     output/final_short.mp4")
    print("#"*70 + "\n")


if __name__ == "__main__":
    main()
