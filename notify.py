"""
notify.py - push a message to the owner's phone through ntfy (free app, no account: https://ntfy.sh).

The phone app subscribes to a private topic name kept in the NTFY_TOPIC secret (never printed).
If NTFY_TOPIC is empty, nothing is sent and the run carries on.

  python notify.py --title "Uploaded" --message "..." [--click URL] [--priority high] [--tags tada]
"""
import argparse
import os
import sys
import urllib.error
import urllib.request


def send(title: str, message: str, click: str = "", priority: str = "default", tags: str = "") -> str:
    topic = (os.environ.get("NTFY_TOPIC") or "").strip()
    if not topic:
        return "ntfy skipped (NTFY_TOPIC secret not set)"
    headers = {"Title": title.encode("utf-8").decode("latin-1", "replace"), "Priority": priority}
    if tags:
        headers["Tags"] = tags
    if click:
        headers["Click"] = click
    req = urllib.request.Request("https://ntfy.sh/" + topic, data=message.encode("utf-8"), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return f"ntfy HTTP {r.status}"
    except urllib.error.HTTPError as e:
        return f"ntfy HTTP {e.code}"
    except Exception as e:                                         # noqa: BLE001
        return f"ntfy {type(e).__name__}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Send a phone notification via ntfy")
    ap.add_argument("--title", required=True)
    ap.add_argument("--message", required=True)
    ap.add_argument("--click", default="")
    ap.add_argument("--priority", default="default", choices=["min", "low", "default", "high", "urgent"])
    ap.add_argument("--tags", default="")
    a = ap.parse_args()
    print(send(a.title, a.message, a.click, a.priority, a.tags))
    sys.exit(0)                                                    # a failed ping never fails the run
