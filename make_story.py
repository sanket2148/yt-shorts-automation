"""
make_story.py - Step 1b (Tall Tale): turn today's topic into a Sam vs Jo story.

Reads output/metadata.json (from 1_research.py), recomputes the exact numbers for that topic,
and writes:
  talltale/script.json      10 lines (spoken words), captions with digits, the story/overlay data
  output/metadata.json      "script" replaced by the story narration (2_voice.py reads it), "style": "talltale"
"""
import argparse
import importlib
import json
import os
import re

import stories
import topics

voice = importlib.import_module("2_voice")   # speakable_text: "$3,322" -> "three thousand three hundred twenty two dollars"

SHORT = re.compile(r"^(a|an|the|to|of|in|on|at|by|and|but|or|so|is|it|he|she|we|i|his|her|my|no|up|for|was)$", re.I)
bare = lambda w: re.sub(r"[^a-z0-9']+", "", w.lower())


def build_line(raw: str) -> dict:
    """'Sam pays ^$150 a month.' -> spoken text, caption chunks ('one@$150'), and the hit word."""
    spoken, caps, hit = [], [], None
    plain = []                                     # plain words waiting to be chunked

    def flush():
        i = 0
        while i < len(plain):
            w, n = plain[i], plain[i + 1] if i + 1 < len(plain) else None
            if n and SHORT.match(bare(w)) and not re.search(r"[,.!?;:]$", w) and len(w + n) <= 11:
                caps.append(f"{w} {n}"); i += 2
            else:
                caps.append(w); i += 1
        plain.clear()

    # "$8 million" is one number: keep it as one token (joined by a no-break space) so it's said "eight million dollars"
    raw = re.sub(r"(\^?\$[\d.,]+)\s+(thousand|million|billion|trillion)\b", lambda m: m.group(1) + "\u00a0" + m.group(2), raw)
    for tok in raw.split(" "):
        if not tok.strip():
            continue
        is_hit = tok.startswith("^")
        tok = tok.lstrip("^")
        said = voice.speakable_text(tok).split()
        if not said:
            continue
        if is_hit and hit is None:
            hit = bare(said[0])
        spoken += said
        if [bare(w) for w in said] != [bare(tok)] and any(ch.isdigit() or ch in "$%&()" for ch in tok):
            flush()
            caps.append(f"{said[0]}@{tok}")        # voice says the words, caption shows the digits
        else:
            plain.extend(said)
    flush()
    return {"text": " ".join(spoken), "caps": " | ".join(caps), "hit": hit}


def main():
    ap = argparse.ArgumentParser(description="Turn today's topic into a Sam vs Jo Tall Tale story")
    ap.add_argument("--metadata", default="output/metadata.json")
    ap.add_argument("--project", default="talltale")
    a = ap.parse_args()

    meta = json.load(open(a.metadata, encoding="utf-8"))
    theme = next(t for t in topics.THEMES if t["id"] == meta["theme_id"])
    params = meta.get("params") or theme["variants"][0]
    calc = theme["calc"](**params)
    st = stories.STORIES[theme["id"]](params, calc)
    assert len(st["lines"]) == 10, f"{theme['id']}: a story needs exactly 10 lines"

    lines = [build_line(l) for l in st["lines"]]
    script = {
        "title": meta["title"],
        "voice": "f5-clone", "lead": 0.05, "outro": 0.12, "music": "bounce",
        "sources": meta.get("sources", []),
        "lines": [{"text": l["text"], "caps": l["caps"], **({"hit": l["hit"]} if l["hit"] else {})} for l in lines],
        "story": {k: v for k, v in st.items() if k != "lines"},
    }
    os.makedirs(a.project, exist_ok=True)
    with open(os.path.join(a.project, "script.json"), "w", encoding="utf-8") as f:
        json.dump(script, f, indent=1, ensure_ascii=False)

    meta["script"] = " ".join(l["text"] for l in lines)
    meta["story_lines"] = st["lines"]
    meta["style"] = "talltale"
    meta["word_count"] = len(meta["script"].split())
    with open(a.metadata, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    print(f"[make_story] {theme['id']}: 10 lines, {meta['word_count']} words -> {a.project}/script.json")
    for raw in st["lines"]:
        print("   ", raw.replace("^", ""))


if __name__ == "__main__":
    main()
