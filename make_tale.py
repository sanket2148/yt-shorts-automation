"""
make_tale.py - Step 1 (true money story): pick the next unused tale and write everything the video needs.

Tales live in data/tales/tales.json (format: talltale/TALES.md). Writes:
  output/metadata.json      title, description (+ sources), tags, the narration ("script") for 2_voice.py
  talltale/script.json      10 lines + the shot plan (story.kind = "tale") for render_talltale.py
  data/cloud_history.json   (HISTORY_PATH) the used tale, so it never repeats

  python make_tale.py                 next unused tale (exit 3 when all are used)
  python make_tale.py --id <tale_id>  a specific tale (test runs; it doesn't have to be verified yet)
  python make_tale.py --check         validate every tale, write nothing
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

from make_story import build_line

TALES_PATH = os.path.join("data", "tales", "tales.json")
# format 2 (six-beat, ~60 s) versions; an entry here replaces the tales.json one with the same id
TALES_V2_PATH = os.path.join("data", "tales", "tales_v2.json")
BEATS = ("hook", "setup", "mocker", "twist", "yousee", "payoff")
HISTORY_PATH = os.environ.get("HISTORY_PATH", os.path.join("data", "history.json"))

SHOTS = {"fence", "counter", "banker", "home", "home2", "banker_laugh", "banker_sad", "pan",
         "counter_stack", "fence_react", "cash", "end"}
CARD_SHOTS = SHOTS - {"counter", "pan", "cash", "end"}
LOOKS = {"man", "woman", "oldman", "oldwoman", "geek"}
MOODS = {"neutral", "smug", "happy", "laugh", "shock", "worried", "angry", "sad", "sly", "proud", "tired", "dizzy", "joy"}
PROPS = {"card", "cash", "stack", "cup", "key", "ticket", "letters", "purse", "parcels", "stamp", "bill", "paper", "book", "sign"}
DISCLAIMER = ("Disclaimer: This video is for educational and entertainment purposes only and does not constitute "
              "financial, legal, or tax advice.")


def load_json(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def words(text):
    return len(re.sub(r"\^", "", text).split())


def check_tale(t: dict) -> list:
    """Every problem with one tale (empty list = ready to render)."""
    if t.get("format") == 2:
        return check_tale_v2(t)
    p = []
    tid = t.get("id", "?")
    lines = t.get("lines") or []
    if len(lines) != 10:
        p.append(f"needs 10 lines, has {len(lines)}")
    title = t.get("title", "")
    if not title or len(title) > 55:
        p.append(f"title missing or over 55 chars ({len(title)})")
    if not re.search(r"\d", title):
        p.append("title has no number")
    for k in ("hero", "other"):
        if t.get(k) not in LOOKS:
            p.append(f"{k} must be one of {sorted(LOOKS)}")
    s = t.get("set") or {}
    if not s.get("sign") or len(s["sign"]) > 14:
        p.append("set.sign missing or over 14 chars")
    if len(s.get("counter", "")) > 10:
        p.append("set.counter over 10 chars")
    total = sum(words(l.get("text", "")) for l in lines)
    if not 90 <= total <= 130:
        p.append(f"{total} words (want 95-125)")
    cards, shots = 0, []
    for i, l in enumerate(lines):
        text, shot = l.get("text", ""), l.get("shot")
        shots.append(shot)
        if words(text) > 17:
            p.append(f"line {i}: {words(text)} words (max 16)")
        if shot not in SHOTS:
            p.append(f"line {i}: unknown shot {shot!r}")
        if l.get("who", "hero") not in ("hero", "other"):
            p.append(f"line {i}: who must be hero/other")
        if l.get("mood") and l["mood"] not in MOODS:
            p.append(f"line {i}: unknown mood {l['mood']!r}")
        if l.get("prop") and l["prop"].split(":")[0] not in PROPS:
            p.append(f"line {i}: unknown prop {l['prop']!r}")
        card = l.get("card")
        if card:
            cards += 1
            if shot not in CARD_SHOTS:
                p.append(f"line {i}: shot {shot} can't show a card")
            if "^" not in text:
                p.append(f"line {i}: has a card but no ^ marker")
            if not card.get("label") or not card.get("value") or card.get("color") not in ("red", "green", "gold"):
                p.append(f"line {i}: card needs label, value, color red|green|gold")
        if text.count("^") > 1:
            p.append(f"line {i}: more than one ^")
        try:
            build_line(text)
        except Exception as e:                                     # noqa: BLE001
            p.append(f"line {i}: can't build spoken text ({e})")
    if shots and shots[-1] != "end":
        p.append("line 9 must use shot 'end'")
    if lines and len(lines[-1].get("cards") or []) != 2:
        p.append("line 9 needs 2 cards")
    if any(a == b for a, b in zip(shots, shots[1:])):
        p.append("same shot twice in a row")
    if len(set(shots)) < 6:
        p.append(f"only {len(set(shots))} different shots (want 6+)")
    if cards > 7:
        p.append(f"{cards} cards (max 7)")
    for m in t.get("math") or []:
        try:
            val = eval(m["expr"], {"__builtins__": {}}, {"round": round, "min": min, "max": max})        # plain arithmetic written by us
            m["_value"] = val
        except Exception as e:                                     # noqa: BLE001
            p.append(f"math {m.get('what')!r}: bad expr ({e})")
    facts = t.get("facts") or []
    if len(facts) < 3 or any(not str(f.get("source", "")).startswith("http") for f in facts):
        p.append("needs 3+ facts, each with an http source")
    return [f"{tid}: {x}" for x in p]


def check_tale_v2(t: dict) -> list:
    """Format 2: the six-beat story (talltale/TALES.md, "Format 2")."""
    p = []
    tid = t.get("id", "?")
    lines = t.get("lines") or []
    if not 13 <= len(lines) <= 20:
        p.append(f"needs 13-20 lines, has {len(lines)}")
    title = t.get("title", "")
    if not title or len(title) > 55:
        p.append(f"title missing or over 55 chars ({len(title)})")
    for k in ("hero", "other"):
        if t.get(k) not in LOOKS:
            p.append(f"{k} must be one of {sorted(LOOKS)}")
    s = t.get("set") or {}
    if not s.get("sign") or len(s["sign"]) > 14:
        p.append("set.sign missing or over 14 chars")
    if len(s.get("counter", "")) > 10:
        p.append("set.counter over 10 chars")
    total = sum(words(l.get("text", "")) for l in lines)
    if not 150 <= total <= 230:
        p.append(f"{total} words (want 160-220)")
    beats = [l.get("beat") for l in lines]
    if any(b not in BEATS for b in beats):
        p.append(f"every line needs a beat from {BEATS}")
    elif lines:
        if beats[0] != "hook" or beats.count("hook") != 1:
            p.append("line 0 (and only line 0) is the hook")
        if beats[-1] != "payoff":
            p.append("the last line is the payoff")
        if "mocker" not in beats[:4]:
            p.append("a mocker line must come by line 3 (viewers leave at seconds 6-13)")
        if beats.count("twist") < 3:
            p.append("needs 3+ twist lines")
        if not any(b == "yousee" and l.get("text", "").startswith("You see") for b, l in zip(beats, lines)):
            p.append('needs a yousee line starting with "You see"')
        order = [BEATS.index(b) for b in beats if b != "mocker"]
        if order != sorted(order):
            p.append("beats out of order (hook, setup, twist, yousee, payoff; mocker anywhere early)")
    cards, shots = 0, []
    for i, l in enumerate(lines):
        text, shot = l.get("text", ""), l.get("shot")
        shots.append(shot)
        if words(text) > 17:
            p.append(f"line {i}: {words(text)} words (max 16)")
        if re.search(r"\b(lesson|subscribe|follow for)\b", text, re.I):
            p.append(f"line {i}: no lesson / subscribe lines (end on the reveal)")
        if shot not in SHOTS:
            p.append(f"line {i}: unknown shot {shot!r}")
        if l.get("who", "hero") not in ("hero", "other"):
            p.append(f"line {i}: who must be hero/other")
        if l.get("mood") and l["mood"] not in MOODS:
            p.append(f"line {i}: unknown mood {l['mood']!r}")
        if l.get("prop") and l["prop"].split(":")[0] not in PROPS:
            p.append(f"line {i}: unknown prop {l['prop']!r}")
        card = l.get("card")
        if card:
            cards += 1
            if shot not in CARD_SHOTS:
                p.append(f"line {i}: shot {shot} can't show a card")
            if "^" not in text:
                p.append(f"line {i}: has a card but no ^ marker")
            if not card.get("label") or not card.get("value") or card.get("color") not in ("red", "green", "gold"):
                p.append(f"line {i}: card needs label, value, color red|green|gold")
        if text.count("^") > 1:
            p.append(f"line {i}: more than one ^")
        try:
            build_line(text)
        except Exception as e:                                     # noqa: BLE001
            p.append(f"line {i}: can't build spoken text ({e})")
    if shots and shots[-1] != "end":
        p.append("the last line must use shot 'end'")
    if "end" in shots[:-1]:
        p.append("shot 'end' only on the last line")
    if lines and len(lines[-1].get("cards") or []) != 2:
        p.append("the last line needs 2 cards")
    if any(a == b for a, b in zip(shots, shots[1:])):
        p.append("same shot twice in a row")
    if len(set(shots)) < 8:
        p.append(f"only {len(set(shots))} different shots (want 8+)")
    if cards > 9:
        p.append(f"{cards} cards (max 9)")
    for m in t.get("math") or []:
        try:
            m["_value"] = eval(m["expr"], {"__builtins__": {}}, {"round": round, "min": min, "max": max})
        except Exception as e:                                     # noqa: BLE001
            p.append(f"math {m.get('what')!r}: bad expr ({e})")
    facts = t.get("facts") or []
    if len(facts) < 3 or any(not str(f.get("source", "")).startswith("http") for f in facts):
        p.append("needs 3+ facts, each with an http source")
    return [f"{tid}: {x}" for x in p]


def load_tales():
    """tales.json, with any format-2 rewrite from tales_v2.json taking the place of the same id."""
    tales = load_json(TALES_PATH, [])
    v2 = {t["id"]: t for t in load_json(TALES_V2_PATH, [])}
    out = [v2.pop(t["id"], t) for t in tales]
    return out + list(v2.values())


def used_ids(history):
    return {h["topic_key"].split(":", 1)[1] for h in history if str(h.get("topic_key", "")).startswith("tale:")}


def description_for(t: dict) -> str:
    srcs = []
    for f in t.get("facts", []):
        if f["source"] not in srcs:
            srcs.append(f["source"])
    tags = " ".join("#" + re.sub(r"[^A-Za-z0-9]", "", x.title()) for x in (t.get("tags") or [])[:3])
    return (f"{t.get('description', '').strip()}\n\n"
            f"Sources:\n" + "\n".join(f"- {s}" for s in srcs[:6]) + "\n\n"
            f"{DISCLAIMER}\n\n#Shorts #MoneyStory {tags}").strip()


def main():
    ap = argparse.ArgumentParser(description="Pick the next true money story and prepare it")
    ap.add_argument("--id", default=None)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--project", default="talltale")
    ap.add_argument("--metadata", default="output/metadata.json")
    ap.add_argument("--no-history", action="store_true", help="don't mark the tale as used (test runs)")
    a = ap.parse_args()

    tales = load_tales()
    problems = [x for t in tales for x in check_tale(t)]
    if a.check:
        print("\n".join(problems) or f"[make_tale] all {len(tales)} tales OK")
        sys.exit(1 if problems else 0)
    bad = {x.split(":")[0] for x in problems}

    history = load_json(HISTORY_PATH, [])
    if a.id:
        tale = next((t for t in tales if t["id"] == a.id), None)
        if not tale:
            sys.exit(f"[make_tale] no tale {a.id!r}")
        if tale["id"] in bad:
            sys.exit("[make_tale] tale has problems:\n" + "\n".join(x for x in problems if x.startswith(tale["id"] + ":")))
    else:
        done = used_ids(history)
        # daily runs only use tales whose facts were re-checked against their sources ("verified": true)
        fresh = [t for t in tales if t["id"] not in done and t["id"] not in bad and t.get("verified") is True]
        if not fresh:
            print("[make_tale] STOP: no unused, verified tale left")
            sys.exit(3)
        tale = fresh[0]

    lines = [build_line(l["text"]) for l in tale["lines"]]
    keep = ("shot", "who", "mood", "prop", "card", "cards", "beat")
    v2 = tale.get("format") == 2
    script = {
        "title": tale["title"], "voice": "f5-clone", "lead": 0.05, "outro": 0.12,
        "music": "none" if v2 else "bounce",           # format 2: voice + sound effects only (no music split)
        "sources": [f["source"] for f in tale["facts"]],
        "lines": [{"text": l["text"], "caps": l["caps"], **({"hit": l["hit"]} if l["hit"] else {})} for l in lines],
        "story": {"kind": "tale", "format": 2 if v2 else 1, "hero": tale["hero"], "other": tale["other"], "set": tale["set"],
                  "lines": [{k: b[k] for k in keep if k in b} for b in tale["lines"]]},
    }
    os.makedirs(a.project, exist_ok=True)
    with open(os.path.join(a.project, "script.json"), "w", encoding="utf-8") as f:
        json.dump(script, f, indent=1, ensure_ascii=False)

    now = datetime.now(timezone.utc).isoformat()
    narration = " ".join(l["text"] for l in lines)
    hook = (tale["lines"][0].get("card") or {}).get("value", "")
    meta = {
        "theme_id": "tale_" + tale["id"], "topic_key": "tale:" + tale["id"], "style": "talltale", "kind": "tale",
        "title": tale["title"], "description": description_for(tale),
        "tags": ["#Shorts", "MoneyStory", "TrueStory", "PersonalFinance"] + [x.title().replace(" ", "") for x in tale.get("tags", [])][:8],
        "script": narration, "story_lines": [l["text"] for l in tale["lines"]], "word_count": len(narration.split()),
        "hook_number": hook, "sources": [{"url": f["source"]} for f in tale["facts"]], "generated_at": now,
    }
    if v2:
        meta["voice_speed"] = 1.12                     # ~3.2 words/s, close to the viral explainers' pace
        meta["format"] = 2
    os.makedirs(os.path.dirname(a.metadata) or ".", exist_ok=True)
    with open(a.metadata, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    if not a.no_history:
        history.append({"theme_id": meta["theme_id"], "topic_key": meta["topic_key"], "title": meta["title"],
                        "hook_number": hook, "date": now})
        os.makedirs(os.path.dirname(HISTORY_PATH) or ".", exist_ok=True)
        with open(HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)

    print(f"[make_tale] {tale['id']}: {meta['title']} ({meta['word_count']} words)")
    for raw in tale["lines"]:
        print("   ", raw["text"].replace("^", ""))


if __name__ == "__main__":
    main()
