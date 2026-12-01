"""
4_upload.py - YouTube Shorts Pipeline: YouTube Data API v3 upload

  --schedule      upload PRIVATE with a publish time (config/publish.json): YouTube makes it public by itself
                  at that time unless someone sets it back to Private in YouTube Studio first (the approval window)
  (default)       upload UNLISTED
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta, timezone
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",  # to confirm WHICH channel we're connected to
]
CHANNEL_CONFIG = os.path.join("config", "channel.json")  # {"handle": "@TheMoneyMathTV"}
PUBLISH_CONFIG = os.path.join("config", "publish.json")  # {"hour_utc": 23, "min_lead_hours": 6}


def publish_enabled() -> bool:
    if os.path.exists(PUBLISH_CONFIG):
        with open(PUBLISH_CONFIG, encoding="utf-8") as f:
            return bool(json.load(f).get("enabled", True))
    return True


def publish_time(now=None):
    """The next publish slot at least min_lead_hours away (the window to stop it), as an RFC 3339 UTC string."""
    cfg = {"hour_utc": 23, "minute_utc": 0, "min_lead_hours": 6}
    if os.path.exists(PUBLISH_CONFIG):
        with open(PUBLISH_CONFIG, encoding="utf-8") as f:
            cfg.update(json.load(f))
    now = now or datetime.now(timezone.utc)
    slot = now.replace(hour=cfg["hour_utc"], minute=cfg["minute_utc"], second=0, microsecond=0)
    while slot - now < timedelta(hours=cfg["min_lead_hours"]):
        slot += timedelta(days=1)
    return slot.strftime("%Y-%m-%dT%H:%M:%SZ")
TOKEN_FILE = "token.json"
CLIENT_SECRETS_FILE = "client_secrets.json"


def get_authenticated_service(client_secrets_path: str = CLIENT_SECRETS_FILE, token_path: str = TOKEN_FILE):
    """
    Authenticates user via OAuth 2.0 and returns YouTube Resource.
    Caches credentials in token.json to avoid re-authenticating on subsequent runs.
    """
    creds = None
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        except Exception as e:
            print(f"[4_upload] Warning: Could not load {token_path}: {e}")
        if creds and not creds.has_scopes(SCOPES):
            print("[4_upload] Saved login is missing required permissions; signing in again...")
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("[4_upload] Refreshing expired OAuth credentials...")
            try:
                creds.refresh(Request())
            except RefreshError:
                # Google revokes refresh tokens after 7 days while the OAuth app is in "Testing" mode
                print("[4_upload] Saved login was expired or revoked by Google; signing in again...")
                creds = None
        if not creds or not creds.valid:
            if not os.path.exists(client_secrets_path):
                raise FileNotFoundError(
                    f"\n[4_upload] ERROR: OAuth credentials file '{client_secrets_path}' not found!\n"
                    "To upload to YouTube:\n"
                    "1. Go to Google Cloud Console (https://console.cloud.google.com)\n"
                    "2. Enable YouTube Data API v3\n"
                    "3. Configure OAuth Consent Screen\n"
                    "4. Create OAuth Client ID (Desktop Application)\n"
                    "5. Download JSON and save as 'client_secrets.json' in this folder.\n"
                    "To test rendering without uploading, run with --dry-run."
                )
            if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
                # No browser on a GitHub runner: fail fast instead of waiting for a sign-in that can't happen
                raise RuntimeError(
                    "[4_upload] YouTube sign-in expired or missing on the CI runner. On your PC, delete "
                    "token.json, sign in again with `python 4_upload.py --video-dir <a saved video folder>`, "
                    "then paste the new token.json into the YOUTUBE_TOKEN_JSON repository secret."
                )
            print("[4_upload] Launching browser OAuth flow for YouTube Data API v3...")
            flow = InstalledAppFlow.from_client_secrets_file(client_secrets_path, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(token_path, "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())
            print(f"[4_upload] Saved OAuth credentials to {token_path}")

    return build("youtube", "v3", credentials=creds)


def expected_channel_handle() -> str:
    if os.path.exists(CHANNEL_CONFIG):
        with open(CHANNEL_CONFIG, "r", encoding="utf-8") as f:
            return json.load(f).get("handle", "").strip()
    return ""


def verify_channel(youtube) -> dict:
    """Refuse to upload unless the signed-in channel is the one in config/channel.json."""
    resp = youtube.channels().list(part="snippet", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        raise RuntimeError("[4_upload] The signed-in Google account has no YouTube channel.")
    snip = items[0]["snippet"]
    actual = (snip.get("customUrl") or "").lower().lstrip("@")
    info = {"channel_id": items[0]["id"], "title": snip.get("title"), "handle": "@" + actual if actual else ""}
    expected = expected_channel_handle().lower().lstrip("@")
    print(f"[4_upload] Connected channel: {info['title']} ({info['handle'] or info['channel_id']})")
    if expected and actual != expected:
        raise RuntimeError(
            f"[4_upload] WRONG CHANNEL: signed in as '{info['title']}' ({info['handle']}), "
            f"but config/channel.json expects '@{expected}'. Nothing was uploaded. "
            f"Delete token.json and run again, choosing the correct channel on the Google sign-in page."
        )
    return info


def format_shorts_title(raw_title: str, max_len: int = 58) -> str:
    """Fit a Shorts title cleanly within max_len without chopping words in half."""
    title = " ".join((raw_title or "Wealth Math Short").split())
    if "#Shorts" not in title and len(title) + len(" #Shorts") <= max_len:
        return f"{title} #Shorts"
    if len(title) <= max_len:
        return title
    cut = title[:max_len].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return cut or title[:max_len]


def upload_video(
    video_path: str = "output/final_short.mp4",
    metadata_path: str = "output/metadata.json",
    client_secrets_path: str = CLIENT_SECRETS_FILE,
    token_path: str = TOKEN_FILE,
    dry_run: bool = False,
    schedule: bool = False
):
    """
    Uploads the video as an UNLISTED Short, or (schedule=True) PRIVATE with a publish time.
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"[4_upload] Error: Video file '{video_path}' not found. Run 3_render.py first!")

    if not os.path.exists(metadata_path):
        raise FileNotFoundError(f"[4_upload] Error: Metadata file '{metadata_path}' not found. Run 1_research.py first!")

    with open(metadata_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    # Clean and prepare tags
    tags = meta.get("tags", ["#Shorts", "PersonalFinance", "MoneyMath", "Investing"])
    clean_tags = [t.lstrip("#") for t in tags]
    if "Shorts" not in clean_tags:
        clean_tags.insert(0, "Shorts")

    title = format_shorts_title(meta.get("title", "Wealth Math Short"), max_len=58)

    description = meta.get("description", "")
    if "#Shorts" not in description:
        description = f"{description}\n\n#Shorts #PersonalFinance #Investing"

    # Disclose AI-cloned narration (YouTube's "altered or synthetic content" label).
    # captions.json sits next to metadata.json and records which voice engine was used.
    synthetic = False
    captions_path = os.path.join(os.path.dirname(metadata_path) or ".", "captions.json")
    if os.path.exists(captions_path):
        with open(captions_path, "r", encoding="utf-8") as f:
            synthetic = json.load(f).get("engine") in ("f5-tts", "kokoro")  # cloned or AI-generated narration

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": clean_tags,
            "categoryId": "27"  # Education / Financial Intelligence
        },
        "status": {
            "privacyStatus": "private" if schedule else "unlisted",
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": synthetic
        }
    }
    if schedule and not publish_enabled():
        print("[4_upload] config/publish.json has \"enabled\": false, so this one goes up UNLISTED instead of scheduled.")
        schedule = False
        body["status"]["privacyStatus"] = "unlisted"
    if schedule:
        body["status"]["publishAt"] = publish_time()   # YouTube needs privacyStatus=private for a scheduled video
    print(f"[4_upload] Altered/synthetic content disclosure: {'YES (AI voice)' if synthetic else 'no'}")

    print("\n" + "="*60)
    print(" [4_upload] YOUTUBE UPLOAD METADATA")
    print("="*60)
    print(f"Title:          {body['snippet']['title']}")
    print(f"Privacy:        {body['status']['privacyStatus'].upper()}"
          + (f" -> PUBLIC at {body['status']['publishAt']}" if schedule else ""))
    print(f"Category ID:    {body['snippet']['categoryId']}")
    print(f"Tags:           {', '.join(body['snippet']['tags'])}")
    print(f"Video File:     {video_path} ({os.path.getsize(video_path)/(1024*1024):.2f} MB)")
    print("="*60)

    if dry_run:
        print("[4_upload] DRY-RUN MODE: Video and metadata verified successfully.")
        print("[4_upload] Skipping live API upload call.")
        return {
            "id": "DRY_RUN_MOCK_ID",
            "url": "https://youtube.com/shorts/DRY_RUN_MOCK_ID",
            "status": "unlisted (dry-run)"
        }

    try:
        youtube = get_authenticated_service(client_secrets_path, token_path)
    except FileNotFoundError as e:
        print(str(e))
        sys.exit(1)
    try:
        channel = verify_channel(youtube)
    except RuntimeError as e:
        print(str(e))
        sys.exit(2)

    print("[4_upload] Initiating resumable video upload to YouTube...")
    media = MediaFileUpload(
        video_path,
        mimetype="video/mp4",
        chunksize=1024 * 1024 * 2,  # 2MB chunks
        resumable=True
    )

    request = youtube.videos().insert(
        part=",".join(body.keys()),
        body=body,
        media_body=media
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            pct = int(status.progress() * 100)
            print(f"[4_upload] Upload progress: {pct}%")

    video_id = response.get("id")
    short_url = f"https://youtube.com/shorts/{video_id}"
    got = response.get("status", {})
    if schedule and not got.get("publishAt"):
        print("[4_upload] WARNING: YouTube did not keep the publish time (the API project may be limited to private "
              "uploads until Google's API audit). The video is PRIVATE; publish it by hand in YouTube Studio.")
    print(f"\n[4_upload] SUCCESS! Video uploaded as {str(got.get('privacyStatus', '?')).upper()}"
          + (f", goes public {got['publishAt']}" if got.get("publishAt") else "") + ":")
    print(f"  Video ID: {video_id}")
    print(f"  Shorts URL: {short_url}")
    print(f"  Privacy: {response.get('status', {}).get('privacyStatus')}")

    return {
        "id": video_id,
        "url": short_url,
        "status": response.get("status", {}).get("privacyStatus"),
        "publish_at": response.get("status", {}).get("publishAt"),
        "channel": channel
    }


def main():
    parser = argparse.ArgumentParser(description="Step 4: Upload YouTube Short via YouTube Data API v3")
    parser.add_argument("--video", type=str, default="output/final_short.mp4", help="Path to video MP4")
    parser.add_argument("--metadata", type=str, default="output/metadata.json", help="Path to metadata JSON")
    parser.add_argument("--secrets", type=str, default=CLIENT_SECRETS_FILE, help="Path to client_secrets.json")
    parser.add_argument("--token", type=str, default=TOKEN_FILE, help="Path to token.json")
    parser.add_argument("--video-dir", type=str, default=None,
                        help="Upload a saved video folder, e.g. output/videos/2026-11-19_mortgage_cost")
    parser.add_argument("--dry-run", action="store_true", help="Validate and simulate upload without making live API call")
    parser.add_argument("--schedule", action="store_true", help="Upload private + scheduled to go public (config/publish.json)")
    args = parser.parse_args()

    import video_library
    folder = args.video_dir
    if folder:
        args.video = os.path.join(folder, "final_short.mp4")
        args.metadata = os.path.join(folder, "metadata.json")
    elif args.video == "output/final_short.mp4":
        folder = video_library.latest_folder()

    result = upload_video(
        video_path=args.video,
        metadata_path=args.metadata,
        client_secrets_path=args.secrets,
        token_path=args.token,
        dry_run=args.dry_run,
        schedule=args.schedule
    )
    if not args.dry_run and isinstance(result, dict) and result.get("id"):
        video_library.record_upload(folder, result)


if __name__ == "__main__":
    main()
