"""
check_login.py - fail in seconds (not after an hour of voice + render) if the YouTube login is dead
or belongs to the wrong channel. Uploads nothing.

  python check_login.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("upload", os.path.join(HERE, "4_upload.py"))
upload = importlib.util.module_from_spec(spec)
spec.loader.exec_module(upload)

try:
    yt = upload.get_authenticated_service()
    info = upload.verify_channel(yt)
except Exception as e:                                             # noqa: BLE001
    print(f"[check_login] YouTube login FAILED: {type(e).__name__}: {e}")
    print("[check_login] Fix: sign in again on the PC, then paste the new token.json into the "
          "YOUTUBE_TOKEN_JSON repository secret.")
    sys.exit(1)
print(f"[check_login] OK: {info['title']} {info['handle']}")
