"""
2_voice.py - YouTube Shorts Pipeline: Voice Synthesis & Timestamps

Converts the narration script from output/metadata.json into output/voice.mp3 and
word/segment timestamps in output/captions.json.

Engines:
  * f5   - Local voice cloning with F5-TTS from config/my_voice.wav (primary).
  * edge - Microsoft Edge-TTS (automatic fallback if F5-TTS fails).

For the cloned voice, word timestamps come from faster-whisper and are aligned back
onto the original script tokens, so captions show the script exactly as written
(e.g. "$1,382,638") even though the narration speaks the numbers out in words.
"""

import os
import re
import sys
import json
import time
import asyncio
import argparse
import difflib
import subprocess
import tempfile

import imageio_ffmpeg

DEFAULT_VOICE = "en-US-ChristopherNeural"

VOICE_SAMPLE = "config/my_voice.wav"
RAW_UPLOAD_CANDIDATES = [f"config/raw_voice_upload.{e}" for e in ("wav", "m4a", "mp3", "aac", "ogg", "flac")]
CLEAN_SAMPLE = "config/my_voice_clean.wav"  # full recording after denoise/levelling
REF_CLIP = "config/my_voice_ref.wav"        # spliced steadiest phrases, <=11.5s
REF_CLIP_TEXT = "config/my_voice_ref.txt"   # exact transcript of REF_CLIP
REF_META = "config/my_voice_ref.json"       # cache key, pitch, duration
REF_RECIPE_VERSION = "3"                    # bump to force the reference to rebuild
MAX_REF_SECONDS = 11.8                      # F5-TTS clips references longer than ~12s
REF_GAP = 0.30                              # pause inserted between spliced phrases

# Pauses inserted between generated chunks (seconds)
PAUSE_SENTENCE = 0.16
PAUSE_CLAUSE = 0.08

# Recording cleanup: cut rumble/hiss, denoise, even out level, normalise loudness
CLEAN_CHAIN = ("highpass=f=80,lowpass=f=11000,afftdn=nr=12:nf=-45:tn=1,"
               "acompressor=threshold=-28dB:ratio=3:attack=5:release=150:makeup=6,"
               "loudnorm=I=-18:TP=-2:LRA=6")
# Final narration polish: broadcast EQ (cut mud, boost vocal clarity & air), compress, Shorts loudness
MASTER_CHAIN = ("highpass=f=85,"
                "equalizer=f=240:t=q:w=1.4:g=-3.0,"
                "equalizer=f=3200:t=q:w=1.2:g=4.0,"
                "highshelf=f=7500:g=3.0,"
                "lowpass=f=13000,"
                "afftdn=nr=6:nf=-50,"
                "acompressor=threshold=-20dB:ratio=3:attack=5:release=140:makeup=2.5,"
                "loudnorm=I=-14:TP=-1.5:LRA=6")

# Exact transcript of config/my_voice.wav (as read by the user).
REF_TRANSCRIPT = (
    "Most people think building real wealth requires earning a massive salary, "
    "yet the math tells a completely different story. If you invest just five hundred "
    "dollars a month at eight percent returns, compound interest quietly turns that "
    "habit into over seven hundred thousand dollars. Look closely at this chart, "
    "because a tiny one percent annual fee can slightly wipe out nearly a quarter of "
    "your final balance. Let's break down the exact numbers so you never leave your "
    "money on the table."
)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def log(msg: str):
    print(f"[2_voice] {msg}", flush=True)


# --------------------------------------------------------------------------------------
# Text normalisation (numbers -> spoken words) for TTS and for alignment
# --------------------------------------------------------------------------------------

def _num_words(value: str) -> str:
    from num2words import num2words
    value = value.replace(",", "")
    if "." in value:
        # "1.03" -> "one point oh three" (how people actually say it)
        whole, frac = value.split(".", 1)
        digits = " ".join("oh" if d == "0" else num2words(int(d)) for d in frac)
        return f"{_num_words(whole or '0')} point {digits}"
    # US style: "three hundred eighty-two" (no "and")
    return num2words(int(value)).replace(" and ", " ").replace(",", "")


_SPECIAL = {
    "401k": "four oh one k", "401(k)": "four oh one k", "401(k)s": "four oh one ks",
    "s&p": "S and P", "etf": "E T F", "etfs": "E T Fs", "ira": "I R A", "iras": "I R As",
    "apr": "A P R", "apy": "A P Y", "irs": "I R S",
}

_NUM_RE = re.compile(r"(\$)?(\d(?:[\d,]*\d)?(?:\.\d+)?)(%|k\b|K\b|m\b|M\b)?")


def speak_token(token: str) -> str:
    """Convert one script token into how it should be spoken."""
    token = re.sub(r"401\(?k\)?", "four oh one k", token, flags=re.I)
    # Years: "2022" -> "twenty twenty-two" (not "two thousand twenty two")
    token = re.sub(r"(?<![\d$,.])(19\d\d|20\d\d)(?!\d|,\d|%|\.\d)",
                   lambda m: __import__("num2words").num2words(int(m.group(1)), to="year"), token)
    core = token.strip(".,!?;:\"'()")
    if core.lower() in _SPECIAL:
        return token.replace(core, _SPECIAL[core.lower()])

    def repl(m):
        dollar, number, suffix = m.group(1), m.group(2), m.group(3)
        words = _num_words(number)
        if suffix in ("k", "K"):
            words += " thousand"
        elif suffix in ("m", "M"):
            words += " million"
        if suffix == "%":
            words += " percent"
        if dollar:
            words += " dollars"
        return words

    return _NUM_RE.sub(repl, token)


_SCALED_MONEY_RE = re.compile(r"\$(\d[\d,]*(?:\.\d+)?)\s+(thousand|million|billion|trillion)\b", re.I)


def speakable_text(script: str) -> str:
    # "$1.38 million" -> "one point three eight million dollars"
    script = re.sub(r"/(mo|month)\b", " a month", script)
    script = re.sub(r"/(yr|year)\b", " a year", script)
    script = _SCALED_MONEY_RE.sub(lambda m: f"{_num_words(m.group(1))} {m.group(2)} dollars", script)
    # "£600 million" -> "six hundred million pounds", "£9" -> "nine pounds"
    script = re.sub(r"£(\d[\d,]*(?:\.\d+)?)\s+(thousand|million|billion|trillion)\b",
                    lambda m: f"{_num_words(m.group(1))} {m.group(2)} pounds", script, flags=re.I)
    script = re.sub(r"£(\d[\d,]*)\b", lambda m: f"{_num_words(m.group(1))} pounds", script)
    # "$700,008.50" -> "seven hundred thousand eight dollars and fifty cents"; "$0.10" -> "ten cents"
    def cents(m):
        d, c = int(m.group(1).replace(",", "")), int(m.group(2))
        parts = ([f"{_num_words(m.group(1))} dollar{'s' if d != 1 else ''}"] if d else []) + \
                ([f"{_num_words(str(c))} cent{'s' if c != 1 else ''}"] if c else [])
        return " and ".join(parts) or "zero dollars"
    script = re.sub(r"\$(\d[\d,]*)\.(\d\d)(?!\d)", cents, script)
    spoken = " ".join(speak_token(t) for t in script.split())
    # Hyphenated number words ("eighty-two") make F5 hesitate; speak them as plain words
    return re.sub(r"(?<=[a-z])-(?=[a-z])", " ", spoken)


def plain_words(text: str) -> list:
    """Lowercase alphanumeric word list used for alignment."""
    return [w for w in re.split(r"[^a-z0-9']+", text.lower().replace("'", "")) if w]


# --------------------------------------------------------------------------------------
# Audio helpers
# --------------------------------------------------------------------------------------

def run_ffmpeg(args: list):
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"] + args
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {res.stderr.strip()[:500]}")


def media_duration(path: str) -> float:
    res = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", res.stderr)
    if not m:
        return 0.0
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)


_whisper_model = None


def get_whisper(model_size: str):
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel
        log(f"Loading faster-whisper '{model_size}' model (CPU, int8)...")
        _whisper_model = WhisperModel(model_size, device="cpu", compute_type="int8")
    return _whisper_model


def whisper_words(audio_path: str, model_size: str) -> list:
    # NOTE: no initial_prompt - giving whisper the exact script makes it skip the
    # opening words as "already heard". Spelling is fixed by align_to_script().
    model = get_whisper(model_size)
    segments, _ = model.transcribe(
        audio_path, language="en", word_timestamps=True, vad_filter=False, beam_size=5,
    )
    out = []
    for seg in segments:
        for w in seg.words or []:
            text = w.word.strip()
            if text:
                out.append({"word": text, "start": float(w.start), "end": float(w.end)})
    return out


# --------------------------------------------------------------------------------------
# Reference clip preparation (cleaned, steadiest phrases, cached)
# --------------------------------------------------------------------------------------

def _clean_source(src: str, out_wav: str, trim_start: float):
    """Denoise + level the raw recording so F5 doesn't clone hiss or volume swings."""
    run_ffmpeg(["-ss", f"{trim_start:.2f}", "-i", src, "-af", CLEAN_CHAIN,
                "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", out_wav])


def _pitch_track(y, sr):
    import numpy as np
    import librosa
    f0, _, _ = librosa.pyin(y.astype(np.float32), fmin=60, fmax=400, sr=sr, frame_length=2048)
    return f0, librosa.times_like(f0, sr=sr)


def _pitch_stats(f0):
    """(median Hz, IQR Hz, count of sudden >25% jumps) over voiced frames."""
    import numpy as np
    p = f0[~np.isnan(f0)]
    if len(p) < 5:
        return 0.0, 999.0, 99
    iqr = float(np.subtract(*np.percentile(p, [75, 25])))
    jumps = int((np.abs(np.diff(np.log(p))) > 0.22).sum())
    return float(np.median(p)), iqr, jumps


def _silences(y, sr, min_len: float = 0.15, rel_db: float = -40.0) -> list:
    """Real pauses in the audio as (start, end) seconds, from frame energy."""
    import numpy as np
    fr = int(0.02 * sr)
    rms = np.array([np.sqrt(np.mean(y[i:i + fr] ** 2)) for i in range(0, len(y) - fr, fr)])
    db = 20 * np.log10(rms + 1e-9)
    quiet = db < (np.percentile(db, 95) + rel_db)
    runs, start = [], None
    for i, q in enumerate(list(quiet) + [False]):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if (i - start) * 0.02 >= min_len:
                runs.append((start * 0.02, i * 0.02))
            start = None
    return runs


def prepare_reference(whisper_size: str) -> tuple:
    """
    Build an ~8-11s reference from the steadiest phrases of the user's recording:
      1. clean the raw upload (denoise, de-rumble, compress, loudness-normalise)
      2. time every phrase with whisper, score it for pitch steadiness
      3. splice the best phrases (original order) with identical 0.3s pauses
    Returns (ref_wav_path, exact_ref_text).
    """
    import numpy as np
    import soundfile as sf

    raw = next((p for p in RAW_UPLOAD_CANDIDATES if os.path.exists(p)), None)
    src = raw or VOICE_SAMPLE
    if not os.path.exists(src):
        # Cloud runs (GitHub Actions) ship only the prepared reference clip, decrypted at run time,
        # never the raw recording. Use it as-is.
        if os.path.exists(REF_CLIP) and os.path.exists(REF_META):
            with open(REF_META, "r", encoding="utf-8") as f:
                meta = json.load(f)
            log(f"No source recording here; using the prepared reference clip {REF_CLIP}")
            return REF_CLIP, meta["text"] + " "
        raise FileNotFoundError(f"Voice sample not found: {src}")

    # Cache: reuse unless the source or this recipe changed
    key = f"{REF_RECIPE_VERSION}|{src}|{os.path.getmtime(src)}"
    if os.path.exists(REF_META):
        try:
            with open(REF_META, "r", encoding="utf-8") as f:
                meta = json.load(f)
            if meta.get("key") == key and os.path.exists(REF_CLIP):
                return REF_CLIP, meta["text"] + " "
        except (json.JSONDecodeError, KeyError):
            pass

    log(f"Building clean reference from {src} ...")
    _clean_source(src, CLEAN_SAMPLE, trim_start=0.5 if raw else 0.0)
    y, sr = sf.read(CLEAN_SAMPLE, dtype="float32")

    words = whisper_words(CLEAN_SAMPLE, whisper_size)
    if not words:
        raise RuntimeError("Could not transcribe the voice sample.")


    # Units = whole sentences of the known transcript (so the text is exact). Each
    # sentence's end is snapped to the nearest real pause (>=0.2s) in the audio.
    timed = align_to_script(REF_TRANSCRIPT, words)
    total = len(y) / sr
    sils = _silences(y, sr, min_len=0.2)
    sent_tokens, cur = [], []
    for w in timed:
        cur.append(w)
        if w["word"].endswith((".", "!", "?")):
            sent_tokens.append(cur)
            cur = []
    if cur:
        sent_tokens.append(cur)

    phrases = []
    prev_cut = sils[0][1] - 0.06 if sils and sils[0][0] <= 0.05 else 0.0
    for toks in sent_tokens:
        t_end = toks[-1]["end"]
        later = [(abs(s - t_end), s, e) for s, e in sils if s > prev_cut + 0.5]
        if later:
            _, s, e = min(later)
            end_cut, next_start = min(s + 0.10, e), e - 0.06
        else:
            end_cut = next_start = total
        phrases.append((prev_cut, end_cut, [w["word"] for w in toks]))
        prev_cut = next_start

    f0, ft = _pitch_track(y, sr)
    global_med = float(np.nanmedian(f0))
    scored = []
    for idx, (a, b, toks) in enumerate(phrases):
        med, iqr, jumps = _pitch_stats(f0[(ft >= a) & (ft <= b)])
        score = iqr + 12 * jumps + 0.5 * abs(med - global_med)
        scored.append((score, idx, a, b, med, iqr, jumps))
        log(f"  sentence {a:5.2f}-{b:5.2f}s pitch {med:4.0f}Hz spread {iqr:3.0f} jumps {jumps} "
            f"score {score:5.1f} | {' '.join(toks)[:60]}")

    chosen, used = [], 0.0
    for s in sorted(scored):
        dur = s[3] - s[2] + (REF_GAP if chosen else 0)
        if used + dur <= MAX_REF_SECONDS:
            chosen.append(s)
            used += dur
    if not chosen:
        raise RuntimeError("No usable sentence (<=11.5s) found in the voice sample.")
    chosen.sort(key=lambda s: s[1])  # keep original speaking order

    fade = int(0.012 * sr)
    gap = np.zeros(int(REF_GAP * sr), dtype=np.float32)
    pieces, texts = [], []
    for _, idx, a, b, *_ in chosen:
        seg = y[int(a * sr):int(b * sr)].copy()
        seg[:fade] *= np.linspace(0, 1, fade)
        seg[-fade:] *= np.linspace(1, 0, fade)
        if pieces:
            pieces.append(gap)
        pieces.append(seg)
        texts.append(" ".join(phrases[idx][2]))

    ref = np.concatenate(pieces)
    sf.write(REF_CLIP, ref, sr, subtype="PCM_16")
    ref_text = " ".join(texts).rstrip(",")
    if not ref_text.endswith((".", "!", "?")):
        ref_text += "."

    # Verify the splice really says ref_text (a wrong ref transcript ruins cloning)
    heard = " ".join(w["word"] for w in whisper_words(REF_CLIP, whisper_size))
    ratio = difflib.SequenceMatcher(a=plain_words(speakable_text(ref_text)),
                                    b=plain_words(speakable_text(heard))).ratio()
    log(f"Reference: {len(ref) / sr:.2f}s, {len(chosen)} phrase(s), transcript match {ratio:.0%}")
    log(f"Reference text: \"{ref_text}\"")
    if ratio < 0.75:
        log(f"WARNING: reference audio may not match its transcript (heard: \"{heard}\")")

    with open(REF_META, "w", encoding="utf-8") as f:
        json.dump({"key": key, "text": ref_text, "pitch_hz": float(np.mean([c[4] for c in chosen])),
                   "duration": len(ref) / sr}, f, indent=2)
    with open(REF_CLIP_TEXT, "w", encoding="utf-8") as f:
        f.write(ref_text)
    return REF_CLIP, ref_text + " "


# --------------------------------------------------------------------------------------
# F5-TTS voice cloning (sentence by sentence, with quality checks)
# --------------------------------------------------------------------------------------

def _patch_torchaudio_load():
    """Patch torchaudio.load to use soundfile, avoiding torchcodec."""
    import soundfile as sf
    import torch
    import torchaudio
    def sf_load(uri, *args, **kwargs):
        data, sr = sf.read(uri, dtype="float32", always_2d=True)
        return torch.from_numpy(data.T.copy()), sr
    # torchaudio.load = sf_load    \"\"\"Patch torchaudio.load to use soundfile, avoiding torchcodec.\"\"\"\n    import soundfile as sf\n    import torch\n    import torchaudio\n    def sf_load(uri, *args, **kwargs):\n        data, sr = sf.read(uri, dtype="float32", always_2d=True)\n        return torch.from_numpy(data.T.copy()), sr\n    torchaudio.load = sf_load
    """torchaudio>=2.9 routes load() through torchcodec, which is broken here; use soundfile."""
    import soundfile as sf
    import torch
    import torchaudio

    def sf_load(uri, *args, **kwargs):
        data, sr = sf.read(uri, dtype="float32", always_2d=True)
        return torch.from_numpy(data.T.copy()), sr

    torchaudio.load = sf_load


def split_for_tts(script_text: str, min_words: int = 8, max_chars: int = 190) -> list:
    """
    Split the script into speakable chunks of whole sentences. Very short sentences are
    merged with the next one; very long ones are split at commas. Returns a list of
    (spoken_text, pause_after_seconds).
    """
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", script_text.strip()) if s]
    merged, buf = [], ""
    for s in sentences:
        buf = f"{buf} {s}".strip()
        if len(buf.split()) >= min_words:
            merged.append(buf)
            buf = ""
    if buf:
        if merged and len(buf.split()) < 6:
            merged[-1] += " " + buf
        else:
            merged.append(buf)

    chunks = []
    for m in merged:
        spoken = speakable_text(m)
        if len(spoken) <= max_chars:
            chunks.append((spoken, PAUSE_SENTENCE))
            continue
        parts, cur = re.split(r"(?<=,)\s+", spoken), ""
        for p in parts:
            if cur and len(cur) + len(p) + 1 > max_chars:
                chunks.append((cur, PAUSE_CLAUSE))
                cur = p
            else:
                cur = f"{cur} {p}".strip()
        if cur:
            chunks.append((cur, PAUSE_SENTENCE))
    if chunks:
        chunks[-1] = (chunks[-1][0], 0.0)
    return chunks


def synthesize_f5(script_text: str, output_audio: str, nfe_step: int, speed: float,
                  whisper_size: str, max_retries: int = 2) -> str:
    import numpy as np
    import soundfile as sf

    os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "mpl"))
    ref_wav, ref_text = prepare_reference(whisper_size)
    with open(REF_META, "r", encoding="utf-8") as f:
        ref_meta = json.load(f)
    target_hz = ref_meta["pitch_hz"]
    # Speaking rate of the reference (characters of speech per second)
    chars_per_sec = len(ref_text) / max(ref_meta["duration"] - REF_GAP, 1.0)

    _patch_torchaudio_load()
    import torch
    import librosa
    from f5_tts.api import F5TTS

    device = "cuda" if torch.cuda.is_available() else "cpu"
    chunks = split_for_tts(script_text)
    log(f"F5-TTS cloning on {device.upper()}: {len(chunks)} chunks, nfe_step={nfe_step}, "
        f"target pitch {target_hz:.0f}Hz")
    if device == "cpu":
        log("CPU inference is slow (roughly 1-2 min per chunk)...")

    t0 = time.time()
    tts = F5TTS(device=device)
    out_sr = 24000
    pieces = []
    tmp = os.path.join(tempfile.gettempdir(), "f5_chunk.wav")

    for ci, (text, pause) in enumerate(chunks, 1):
        expected = len(text) / chars_per_sec / speed
        best = None
        for attempt in range(max_retries + 1):
            seed = 42 + attempt * 1000 + ci
            tts.infer(ref_file=ref_wav, ref_text=ref_text, gen_text=text, nfe_step=nfe_step,
                      speed=speed, file_wave=tmp, remove_silence=False, seed=seed,
                      show_info=lambda *a, **k: None)
            y, sr = sf.read(tmp, dtype="float32")
            if y.ndim > 1:
                y = y.mean(axis=1)
            out_sr = sr
            y, _ = librosa.effects.trim(y, top_db=38, frame_length=1024, hop_length=256)
            med, iqr, jumps = _pitch_stats(_pitch_track(y, sr)[0])
            pitch_dev = abs(med - target_hz) / target_hz
            pace = (len(y) / sr) / expected
            # Pitch jumps scale with length (normal intonation): allow ~1 per 1.5s of speech
            secs = len(y) / sr
            jump_rate = jumps / max(secs, 1.0)
            allowed_jumps = max(3, int(secs / 1.5))
            # lower is better: pitch off-target, sudden jumps, rushed/dragged pace
            score = pitch_dev * 100 + jump_rate * 15 + abs(1 - pace) * 40
            ok = pitch_dev <= 0.08 and jumps <= allowed_jumps and 0.7 <= pace <= 1.4
            log(f"  chunk {ci}/{len(chunks)} try {attempt + 1}: pitch {med:4.0f}Hz "
                f"({pitch_dev:+.0%}), jumps {jumps}, pace x{pace:.2f} -> {'OK' if ok else 'retry'}")
            if best is None or score < best[0]:
                best = (score, y)
            if ok:
                break
        y = best[1]
        fade = int(0.01 * out_sr)
        y[:fade] *= np.linspace(0, 1, fade)
        y[-fade:] *= np.linspace(1, 0, fade)
        pieces.append(y)
        if pause > 0:
            pieces.append(np.zeros(int(pause * out_sr), dtype=np.float32))

    if os.path.exists(tmp):
        os.remove(tmp)
    lead = np.zeros(int(0.04 * out_sr), dtype=np.float32)
    audio = np.concatenate([lead] + pieces + [lead])
    raw_wav = os.path.splitext(output_audio)[0] + "_raw.wav"
    sf.write(raw_wav, audio, out_sr, subtype="PCM_16")
    log(f"F5-TTS finished in {time.time() - t0:.0f}s")

    # Studio clarity polish: cut mud, boost presence & air, Shorts loudness (-14 LUFS)
    run_ffmpeg(["-i", raw_wav, "-af", MASTER_CHAIN,
                "-ar", "44100", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "192k", output_audio])
    os.remove(raw_wav)
    return " ".join(c[0] for c in chunks)


def align_to_script(script_text: str, wwords: list) -> list:
    """Map whisper word timings onto the original script tokens."""
    tokens = script_text.split()

    # Spoken sub-words of the script, each tagged with its token index
    ref, owner = [], []
    for i, tok in enumerate(tokens):
        for w in plain_words(speak_token(tok)):
            ref.append(w)
            owner.append(i)

    # Whisper sub-words (numbers expanded the same way), timings split evenly
    hyp, hyp_t = [], []
    for w in wwords:
        subs = plain_words(speak_token(w["word"])) or [w["word"].lower()]
        span = (w["end"] - w["start"]) / len(subs)
        for k, s in enumerate(subs):
            hyp.append(s)
            hyp_t.append((w["start"] + k * span, w["start"] + (k + 1) * span))

    times = [None] * len(ref)
    sm = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = hyp_t[b + k]

    # Interpolate unmatched sub-words between known neighbours
    total_end = wwords[-1]["end"] if wwords else 0.0
    i = 0
    while i < len(times):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        left = times[i - 1][1] if i > 0 else (wwords[0]["start"] if wwords else 0.0)
        right = times[j][0] if j < len(times) else total_end
        step = max(right - left, 0.0) / (j - i)
        for k in range(i, j):
            times[k] = (left + (k - i) * step, left + (k - i + 1) * step)
        i = j

    words = []
    for t_idx, tok in enumerate(tokens):
        spans = [times[k] for k in range(len(ref)) if owner[k] == t_idx]
        if not spans:  # punctuation-only token: glue to previous word
            if words:
                words[-1]["word"] += " " + tok
            continue
        start, end = round(spans[0][0], 3), round(spans[-1][1], 3)
        words.append({"word": tok, "start": start, "end": end,
                      "duration": round(end - start, 3)})

    matched = sum(n for _, _, n in sm.get_matching_blocks()) / max(len(ref), 1)
    log(f"Caption alignment: {matched:.0%} of spoken words matched by whisper")
    return words


# --------------------------------------------------------------------------------------
# Edge-TTS fallback
# --------------------------------------------------------------------------------------

async def synthesize_edge(script_text: str, output_audio: str, voice: str, rate: str,
                          volume: str = "+0%") -> list:
    import edge_tts
    log(f"Edge-TTS with voice: {voice}")
    communicate = edge_tts.Communicate(text=script_text, voice=voice, rate=rate,
                                       volume=volume, boundary="WordBoundary")
    audio_bytes = bytearray()
    raw_words = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            # offset/duration are in 100-ns ticks
            start = round(chunk["offset"] / 1e7, 3)
            dur = round(chunk["duration"] / 1e7, 3)
            text = chunk["text"].strip()
            if text:
                raw_words.append({"word": text, "start": start,
                                  "end": round(start + dur, 3), "duration": dur})
    with open(output_audio, "wb") as f:
        f.write(audio_bytes)
    return raw_words


# --------------------------------------------------------------------------------------
# Captions
# --------------------------------------------------------------------------------------

def group_words_into_segments(words: list, max_words: int = 3, max_duration: float = 1.8) -> list:
    """Group words into short 2-3 word kinetic caption segments."""
    segments, chunk = [], []

    def flush():
        segments.append({"start": chunk[0]["start"], "end": chunk[-1]["end"],
                         "text": " ".join(w["word"] for w in chunk), "words": list(chunk)})

    for w in words:
        chunk.append(w)
        is_sentence_end = w["word"].endswith((".", "!", "?"))
        if (len(chunk) >= max_words or is_sentence_end
                or chunk[-1]["end"] - chunk[0]["start"] >= max_duration):
            flush()
            chunk = []
    if chunk:
        flush()
    return segments


def write_captions(path: str, words: list, total_duration: float, engine: str, voice: str,
                   rate: str = "+0%", volume: str = "+0%"):
    segments = group_words_into_segments(words)
    data = {
        "engine": engine,
        "voice": voice,
        "rate": rate,
        "volume": volume,
        "total_duration": round(total_duration, 3),
        "word_count": len(words),
        "words": words,
        "segments": segments,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    log(f"Generated captions: {path} ({len(words)} words, {len(segments)} segments)")


# --------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(description="Step 2: Voice Generation & Caption Timestamps")
    p.add_argument("--input", default="output/metadata.json")
    p.add_argument("--output-audio", default="output/voice.mp3")
    p.add_argument("--output-captions", default="output/captions.json")
    p.add_argument("--engine", choices=["auto", "f5", "edge"], default="auto",
                   help="auto = F5-TTS voice clone, falling back to Edge-TTS on failure")
    p.add_argument("--voice", default=DEFAULT_VOICE, help="Edge-TTS voice (fallback)")
    p.add_argument("--rate", default="+0%", help="Edge-TTS speech rate (fallback)")
    p.add_argument("--nfe-step", type=int, default=32,
                   help="F5-TTS denoising steps (16 = fast, 32 = best quality)")
    p.add_argument("--speed", type=float, default=None,
                   help="F5-TTS speaking speed (default: metadata.json 'voice_speed', else 1.06)")
    p.add_argument("--whisper-model", default="base", help="faster-whisper model size")
    args = p.parse_args()

    if not os.path.exists(args.input):
        log(f"Error: '{args.input}' not found. Run 1_research.py first!")
        sys.exit(1)
    with open(args.input, "r", encoding="utf-8") as f:
        meta = json.load(f)
    script_text = (meta.get("script") or "").strip()
    if args.speed is None:
        args.speed = float(meta.get("voice_speed") or 1.06)
    if args.rate == "+0%" and args.speed != 1.06:          # the Edge fallback speeds up the same amount
        args.rate = f"{round((args.speed / 1.06 - 1) * 100):+d}%"
    if not script_text:
        log("Error: 'script' is missing or empty in metadata.json!")
        sys.exit(1)

    for path in (args.output_audio, args.output_captions):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    log(f"Script length: {len(script_text.split())} words")

    if args.engine in ("auto", "f5"):
        try:
            spoken = synthesize_f5(script_text, args.output_audio, args.nfe_step,
                                   args.speed, args.whisper_model)
            log("Extracting word timestamps with faster-whisper...")
            wwords = whisper_words(args.output_audio, args.whisper_model)
            if not wwords:
                raise RuntimeError("faster-whisper returned no words for the cloned audio.")
            words = align_to_script(script_text, wwords)
            duration = media_duration(args.output_audio) or words[-1]["end"]
            log(f"Generated cloned voice: {args.output_audio} ({duration:.2f}s)")
            write_captions(args.output_captions, words, duration, "f5-tts",
                           f"cloned:{VOICE_SAMPLE}")
            return
        except Exception as e:
            if args.engine == "f5":
                log(f"F5-TTS failed: {e}")
                sys.exit(1)
            log(f"F5-TTS failed ({type(e).__name__}: {e}). Falling back to Edge-TTS.")

    words = asyncio.run(synthesize_edge(script_text, args.output_audio, args.voice, args.rate))
    duration = words[-1]["end"] if words else 0.0
    log(f"Generated Edge-TTS voice: {args.output_audio} (~{duration:.2f}s)")
    write_captions(args.output_captions, words, duration, "edge-tts", args.voice, args.rate)


if __name__ == "__main__":
    main()
