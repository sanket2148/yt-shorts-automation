# High-RPM YouTube Shorts Pipeline: Personal Finance & Wealth Math

An automated, modular pipeline for producing high-CPM, high-retention 1080x1920 (9:16) YouTube Shorts in the **Personal Finance & Wealth Math** niche targeting Tier-1 English audiences (US, UK, CA, AU).

The pipeline pairs real-time financial news feeds with deterministic Python calculations to produce verified wealth math breakdowns (compound interest, hidden 1% fee drag, 7% mortgage interest, inflation erosion, index fund compounding).

---

## Architecture & Workflow

```mermaid
flowchart LR
    A["1_research.py<br/>(Finance Feeds + Math)"] --> B["2_voice.py<br/>(Edge-TTS + Timestamps)"]
    B --> C["3_render.py<br/>(Matplotlib + FFmpeg)"]
    C --> D["4_upload.py<br/>(YouTube Data API v3)"]
```

| Step | Script | Description | Primary Outputs |
| :--- | :--- | :--- | :--- |
| **1** | [`1_research.py`](file:///c:/Users/a/yt-shorts-automation/1_research.py) | Scrapes CNBC, MarketWatch, Federal Reserve & Google News Finance feeds; checks [`data/history.json`](file:///c:/Users/a/yt-shorts-automation/data/history.json) to eliminate duplicate topics; executes [`finance_calculator.py`](file:///c:/Users/a/yt-shorts-automation/finance_calculator.py) for exact compound numbers. | `output/metadata.json` |
| **2** | [`2_voice.py`](file:///c:/Users/a/yt-shorts-automation/2_voice.py) | Converts narration script to crisp voiceover via free Microsoft Edge-TTS (`en-US-ChristopherNeural`), capturing exact millisecond `WordBoundary` timestamps. | `output/voice.mp3`<br/>`output/captions.json` |
| **3** | [`3_render.py`](file:///c:/Users/a/yt-shorts-automation/3_render.py) | Composites Bloomberg/Apple dark-mode (`#0B0F19`) 1080x1920 30fps video with progressive animated Matplotlib wealth charts (`#10B981` vs. `#EF4444`), big kinetic hook numbers, and center-safe ASS karaoke subtitles. | `output/final_short.mp4` |
| **4** | [`4_upload.py`](file:///c:/Users/a/yt-shorts-automation/4_upload.py) | Uploads `final_short.mp4` as **strictly unlisted** (`privacyStatus="unlisted"`) via official YouTube Data API v3, applying SEO title, verified source URLs, and disclaimer. | Live Shorts Link |

---

## Directory Structure

```text
yt-shorts-automation/
├── .venv/                      # Python virtual environment (Python 3.12)
├── data/
│   └── history.json            # Deduplication database preventing repeat topics
├── output/                     # Generated artifacts
│   ├── metadata.json           # Title, script, exact math, sources, chart data
│   ├── voice.mp3               # 45-second narration audio
│   ├── captions.json           # Word-level millisecond timestamps
│   ├── captions.ass            # Styled center-safe kinetic ASS subtitles
│   ├── chart_animated.mp4      # Matplotlib animated progressive chart
│   └── final_short.mp4         # Master 1080x1920 MP4 ready for YouTube
├── 1_research.py               # Step 1: Research, deduplication & math
├── 2_voice.py                  # Step 2: Edge-TTS synthesis
├── 3_render.py                 # Step 3: FFmpeg & Matplotlib video compositor
├── 4_upload.py                 # Step 4: YouTube Data API v3 unlisted upload
├── finance_calculator.py       # Deterministic financial math engine
├── run_pipeline.py             # Master pipeline runner
├── requirements.txt            # Python dependencies
├── client_secrets.json.example # Template for YouTube OAuth credentials
├── client_secrets.json         # (User-provided) Your YouTube API credentials
└── README.md
```

---

## Setup & Prerequisites

### 1. Python Environment
The virtual environment is pre-configured in `.venv`. To re-install or verify dependencies:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. FFmpeg
The pipeline uses the bundled `imageio-ffmpeg` binary (FFmpeg 9.0.2 with `libass`, `libfreetype`, and `libx264` enabled) automatically. No external FFmpeg installation is required.

---

## Google Cloud Console & YouTube OAuth Setup

To enable automated uploads via `4_upload.py`:

1. **Create a Google Cloud Project**:
   - Navigate to the [Google Cloud Console](https://console.cloud.google.com/).
   - Click **Select a project** > **New Project**, name it (e.g. `ShortsAutomation`), and click **Create**.

2. **Enable YouTube Data API v3**:
   - In the left sidebar, navigate to **APIs & Services** > **Library**.
   - Search for `YouTube Data API v3`, select it, and click **Enable**.

3. **Configure OAuth Consent Screen**:
   - Go to **APIs & Services** > **OAuth consent screen**.
   - Select **External** and click **Create**.
   - Fill in:
     - **App name**: `Shorts Uploader`
     - **User support email**: Your Gmail address
     - **Developer contact information**: Your Gmail address
   - In **Scopes**, click **Add or Remove Scopes** and add:
     - `https://www.googleapis.com/auth/youtube.upload`
   - In **Test users**, add your own Google/YouTube email address and click **Save**.

4. **Create OAuth Client ID**:
   - Go to **APIs & Services** > **Credentials**.
   - Click **+ Create Credentials** > **OAuth client ID**.
   - Select Application type: **Desktop app**.
   - Set Name to `Shorts Desktop Client` and click **Create**.

5. **Download Credentials File**:
   - Click the Download icon (⬇) next to your newly created Client ID.
   - Rename the downloaded JSON file to `client_secrets.json`.
   - Place `client_secrets.json` directly into the project root directory (`c:\Users\a\yt-shorts-automation\client_secrets.json`).

*(On the first production upload, `4_upload.py` will open your default browser to authorize your channel and will cache your login in `token.json` for all future automated runs).*

---

## How to Run the Pipeline

### Dry-Run Mode (Full End-to-End Test Without Live Upload)
Runs research, math, voice synthesis, animated chart rendering, and full 1080x1920 video generation, verifying YouTube metadata without calling the upload API:
```powershell
.\.venv\Scripts\python.exe run_pipeline.py --dry-run
```

### Production Run (With Unlisted YouTube Upload)
```powershell
.\.venv\Scripts\python.exe run_pipeline.py
```

### Skip Upload Mode
```powershell
.\.venv\Scripts\python.exe run_pipeline.py --skip-upload
```

### Run an Individual Step
```powershell
# Step 1: Generate metadata and calculate math
.\.venv\Scripts\python.exe run_pipeline.py --step 1

# Step 2: Synthesize voice and extract timestamps
.\.venv\Scripts\python.exe run_pipeline.py --step 2

# Step 3: Render 1080x1920 MP4
.\.venv\Scripts\python.exe run_pipeline.py --step 3

# Step 4: Upload to YouTube (simulated with dry-run)
.\.venv\Scripts\python.exe run_pipeline.py --step 4 --dry-run
```

### Force a Specific Financial Theme
```powershell
.\.venv\Scripts\python.exe run_pipeline.py --dry-run --theme fee_drag
.\.venv\Scripts\python.exe run_pipeline.py --dry-run --theme mortgage_cost
.\.venv\Scripts\python.exe run_pipeline.py --dry-run --theme compound_early
.\.venv\Scripts\python.exe run_pipeline.py --dry-run --theme inflation_trap
.\.venv\Scripts\python.exe run_pipeline.py --dry-run --theme sp500_millionaire
```

---

## Visual Design & YouTube Shorts Safe Zones

- **Resolution**: 1080x1920 (9:16 vertical), 30fps, H.264 video, AAC 192kbps audio.
- **Top Safe Zone (`Y = 0 to 280`)**:
  - `Y = 0`: 10px emerald watch retention progress bar (`#10B981`).
  - `Y = 160`: Header pill badge (`📊 PERSONAL FINANCE`).
- **Center Visual Stage (`Y = 360 to 1100`)**:
  - `t = 0.5s to 11.5s`: Glassmorphic Big Hook Card with giant numbers (`$135,195`).
  - `t = 12.0s to 27.5s`: Progressive animated Matplotlib chart (`#10B981` vs. `#EF4444`).
  - `t = 28.0s to end`: Breakdown takeaway data card.
- **Center-Safe Kinetic Captions (`Y ≈ 1400`)**:
  - Configured at `MarginV = 480`, `MarginL = 140`, `MarginR = 160`.
  - Avoids the bottom 380px YouTube Shorts UI (title, audio icon, channel subscribe button) and the right 140px interaction rail (Like, Comment, Share, Remix).
  - High-retention kinetic styling: Active spoken word lights up in glowing yellow (`&H00FFFF&`) with a 6px deep black stroke.

## Video Library

Every successful render is saved in its own folder:

```
output/videos/2026-11-19_mortgage_cost/
    final_short.mp4  metadata.json  voice.mp3  captions.json  thumbnail.jpg
    upload.json      <- added after a real upload (video ID + Shorts URL)
```

- `output/` keeps the latest working files; `output/latest_video.txt` points to the newest folder.
- A second video on the same topic and day goes to `..._2`, so nothing is overwritten.
- Upload a specific saved video: `python 4_upload.py --video-dir output/videos/2026-11-19_mortgage_cost`
- Skip saving a copy: `python 3_render.py --no-archive`
