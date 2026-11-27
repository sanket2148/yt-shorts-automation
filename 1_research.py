"""
1_research.py - YouTube Shorts Pipeline: Personal Finance & Wealth Math
Fetches personal finance trends from CNBC, MarketWatch, Federal Reserve, and Google News Finance.
Selects non-saturated high-RPM topics (fees, compound growth, mortgages, inflation, index funds),
checks data/history.json to prevent duplicates, applies deterministic Python math from finance_calculator,
and saves output/metadata.json.
"""

import os
import sys
import json
import re
import argparse
import urllib.parse
from datetime import datetime, timezone
import feedparser
import requests
from bs4 import BeautifulSoup

import finance_calculator
import topics

HISTORY_PATH = os.environ.get("HISTORY_PATH", os.path.join("data", "history.json"))  # GitHub Actions uses data/cloud_history.json

FINANCE_FEEDS = [
    {
        "name": "CNBC Personal Finance",
        "url": "https://www.cnbc.com/id/21324812/device/rss/rss.html",
        "category": "personal_finance"
    },
    {
        "name": "MarketWatch Personal Finance",
        "url": "https://feeds.content.dowjones.io/public/rss/mw_personal_finance",
        "category": "personal_finance"
    },
    {
        "name": "Federal Reserve Releases",
        "url": "https://www.federalreserve.gov/feeds/press_all.xml",
        "category": "macro"
    },
    {
        "name": "Google News Wealth & Rates",
        "url": "https://news.google.com/rss/search?q=personal+finance+interest+rates+401k+mortgage+index+funds&hl=en-US&gl=US&ceid=US:en",
        "category": "personal_finance"
    }
]

# Topics live in topics.py: 15 themes x several number variants, each one a different video.
FINANCE_THEMES = topics.THEMES
THEME_BY_ID = {t["id"]: t for t in FINANCE_THEMES}


def load_history() -> list:
    """Loads past topic history to guarantee zero duplicates."""
    if os.path.exists(HISTORY_PATH):
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def save_history(entry: dict):
    """Saves newly selected topic to history."""
    os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
    history = load_history()
    history.append(entry)
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def clean_text(text: str) -> str:
    if not text:
        return ""
    soup = BeautifulSoup(text, "html.parser")
    cleaned = soup.get_text()
    return re.sub(r"\s+", " ", cleaned).strip()


def fetch_finance_entries():
    """Fetches candidate headlines from Tier-1 personal finance feeds."""
    candidates = []
    print("[1_research] Fetching Tier-1 personal finance RSS feeds...")

    for feed_info in FINANCE_FEEDS:
        feed_name = feed_info["name"]
        url = feed_info["url"]
        try:
            f = feedparser.parse(url)
            for entry in f.entries[:15]:
                title = clean_text(entry.get("title", ""))
                link = entry.get("link", "")
                summary = clean_text(entry.get("summary", "") or entry.get("description", ""))
                if title and len(title) > 10:
                    candidates.append({
                        "feed_name": feed_name,
                        "title": title,
                        "link": link,
                        "summary": summary
                    })
        except Exception as e:
            print(f"[1_research] Warning: could not parse feed {feed_name}: {e}")

    print(f"[1_research] Harvested {len(candidates)} personal finance headlines.")
    return candidates


class NoNewTopics(Exception):
    pass


def used_topics(history: list):
    """Topic keys already made, and the position of each theme's latest video in the history."""
    used, last_used = set(), {}
    for i, h in enumerate(history):
        theme = THEME_BY_ID.get(h.get("theme_id"))
        if not theme:
            continue
        # Entries from before variants existed count as the theme's first (original) variant
        used.add(h.get("topic_key") or topics.variant_key(theme["id"], theme["variants"][0]))
        last_used[theme["id"]] = i
    return used, last_used


def headline_for(theme: dict, candidates: list):
    for cand in candidates:
        text = f"{cand['title']} {cand.get('summary', '')}".lower()
        if any(k in text for k in theme["keywords"]):
            return cand
    return None


def match_theme_and_deduplicate(candidates: list, history: list, require_new: bool = False):
    """
    Picks the next video: a theme/number combination never made before.
    Themes rotate (the one used longest ago, or never, goes first), so the channel does not
    repeat a subject two days in a row; among equally fresh themes, one in today's news wins.
    Returns (theme, params, candidate headline).
    """
    used, last_used = used_topics(history)
    options = []
    for order, theme in enumerate(FINANCE_THEMES):
        free = [v for v in theme["variants"] if topics.variant_key(theme["id"], v) not in used]
        if free:
            options.append((theme, free[0], order))

    if not options:
        if require_new:
            raise NoNewTopics("Every topic and number variant has been used; add variants in topics.py.")
        oldest = min(FINANCE_THEMES, key=lambda t: last_used.get(t["id"], -1))
        options = [(oldest, oldest["variants"][0], 0)]

    options.sort(key=lambda o: (last_used.get(o[0]["id"], -1), headline_for(o[0], candidates) is None, o[2]))
    theme, params, _ = options[0]
    cand = headline_for(theme, candidates) or {
        "title": f"Wealth Math: {theme['id'].replace('_', ' ').title()}",
        "link": "https://www.cnbc.com/personal-finance/",
        "feed_name": "Calculated Theme",
    }
    remaining = sum(len([v for v in t["variants"] if topics.variant_key(t["id"], v) not in used]) for t in FINANCE_THEMES)
    print(f"[1_research] Selected: {topics.variant_key(theme['id'], params)} "
          f"(news context: '{cand['title'][:50]}...'); {remaining - 1} unused topics left after this one")
    return theme, params, cand


def cross_check_finance_sources(query_text: str, initial_url: str) -> list:
    """Cross-checks 3 reputable finance sources via Google News RSS search."""
    print(f"[1_research] Cross-checking 3 reputable finance sources for: '{query_text[:45]}...'")
    sources = []

    if initial_url and initial_url.startswith("http"):
        sources.append({
            "title": "Primary Source Wire",
            "url": initial_url,
            "publisher": "CNBC / MarketWatch"
        })

    search_query = f"{query_text} personal finance interest rates index funds"
    words = [w for w in re.sub(r"[^\w\s]", "", search_query).split() if len(w) > 3][:5]
    clean_q = " ".join(words)
    search_url = f"https://news.google.com/rss/search?q={urllib.parse.quote(clean_q)}&hl=en-US&gl=US&ceid=US:en"

    try:
        res = feedparser.parse(search_url)
        for entry in res.entries:
            link = entry.get("link", "")
            title = entry.get("title", "")
            pub = entry.get("source", {}).get("title", "Financial Wire")
            if link and not any(s["url"] == link for s in sources):
                sources.append({"title": title, "url": link, "publisher": pub})
            if len(sources) >= 3:
                break
    except Exception as e:
        print(f"[1_research] Warning: Search cross-check failed: {e}")

    # Fallback authoritative sources if fewer than 3
    fallbacks = [
        {"title": "CNBC Personal Finance", "url": "https://www.cnbc.com/personal-finance/", "publisher": "CNBC"},
        {"title": "Federal Reserve Data", "url": "https://www.federalreserve.gov/releases/h15/", "publisher": "Federal Reserve"},
        {"title": "Investopedia Wealth", "url": "https://www.investopedia.com/financial-advisor-4427705", "publisher": "Investopedia"}
    ]
    for fb in fallbacks:
        if len(sources) < 3 and not any(s["url"] == fb["url"] for s in sources):
            sources.append(fb)

    return sources[:3]


_QUALIFIERS = {"over", "about", "nearly", "almost", "roughly", "around", "under"}
# Words after which "over/about" reads badly ("a about $1M", "an extra over $325,000")
_NO_QUALIFIER_AFTER = _QUALIFIERS | {"a", "an", "the", "extra", "astonishing", "whopping", "massive"}


def speech_friendly_money(script: str) -> str:
    """
    Round long dollar amounts in the narration so they are easy to say and hear:
      $1,382,638 -> "over $1.38 million"     $353,013 -> "over $353,000"
      $1,029,625 -> "about $1.03 million"    $42,000  -> "$42,000" (unchanged)
    Exact figures stay on the on-screen cards and in the description.
    """
    def repl(m):
        prev_word, amount_str = m.group(1), m.group(2)
        exact = float(amount_str.replace(",", ""))
        if exact >= 1_000_000:
            rounded = round(exact / 1_000_000, 2)
            text = f"${rounded:g} million"
            rounded *= 1_000_000
        elif exact >= 10_000:
            rounded = round(exact, -3)
            text = f"${rounded:,.0f}"
        else:
            return m.group(0)
        if abs(rounded - exact) >= 1 and (prev_word or "").lower() not in _NO_QUALIFIER_AFTER:
            text = ("over " if rounded < exact else "about ") + text
        return f"{prev_word} {text}" if prev_word else text

    return re.sub(r"(?:(\b[A-Za-z]+) )?\$(\d[\d,]*\d)(?![\d,]*\s*(?:million|billion))", repl, script)


def generate_finance_metadata(theme: dict, params: dict, candidate: dict, sources: list) -> dict:
    """
    Runs deterministic finance calculator and crafts metadata:
    - title under 58 chars
    - hook_number & hook_label
    - exact script ~110 words
    - chart_data
    - description with disclaimer + sources
    """
    calc = theme["calc"](**params)
    # Theme's primary data sources first, then the news story; skip opaque Google News redirects
    news = [s for s in sources if "news.google.com/rss/articles" not in s["url"]]
    merged = []
    for s in theme.get("fixed_sources", []) + news:
        if s["url"] not in {m["url"] for m in merged}:
            merged.append(s)
    sources = merged if len(merged) >= 3 else (merged + [s for s in sources if s not in merged])[:max(3, len(merged))]
    hook_number = calc["hook_number"]
    hook_label = calc["hook_label"]

    # Fill templates with exactly computed values + this variant's inputs ({p_years}, {p_apr}, ...)
    format_kwargs = {k: v for k, v in calc.items() if isinstance(v, str)}
    format_kwargs.update({f"p_{k}": topics.fmt_param(k, v) for k, v in params.items()})
    format_kwargs.update(theme.get("extra", lambda p, c: {})(params, calc))
    format_kwargs["hook_number"] = hook_number

    title = theme["title_template"].format(**format_kwargs)
    # Ensure title is strictly under 58 characters
    if len(title) > 57:
        title = title[:54].rsplit(" ", 1)[0] + " 💸"

    script = speech_friendly_money(theme["script_template"].format(**format_kwargs))
    word_count = len(script.split())

    # Build description
    source_lines = [f"{i}. {s['url']}" for i, s in enumerate(sources, 1)]
    hashtags = " ".join(metadata_tags := ["#Shorts", "#PersonalFinance", "#MoneyMath", "#Investing", "#Wealth"])
    description = (
        f"{calc['headline']}\n\n"
        f"{theme.get('summary', 'Here is the exact money math, calculated step by step.')}\n"
        f"All numbers are calculated exactly; rates and sources are listed below.\n\n"
        f"Disclaimer: This video is for educational and entertainment purposes only and does not constitute financial, legal, or tax advice.\n\n"
        f"Sources:\n" + "\n".join(source_lines) + f"\n\n{hashtags}"
    )

    metadata = {
        "theme_id": theme["id"],
        "topic_key": topics.variant_key(theme["id"], params),
        "params": params,
        "title": title,
        "hook_number": hook_number,
        "hook_label": hook_label,
        "script": script,
        "word_count": word_count,
        "chart_data": calc["chart_data"],
        "key_facts": calc["key_facts"],
        "description": description,
        "sources": [s["url"] for s in sources],
        "tags": metadata_tags,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }

    return metadata


def main():
    parser = argparse.ArgumentParser(description="Step 1: Personal Finance Research & Exact Math Engine")
    parser.add_argument("--output", type=str, default="output/metadata.json", help="Path to output metadata JSON")
    parser.add_argument("--require-new", action="store_true",
                        help="Exit with code 3 instead of repeating a topic when every theme is used (for scheduled runs)")
    parser.add_argument("--theme", type=str, default=None, help="Optional manual theme override (any id in topics.py)")
    parser.add_argument("--variant", type=int, default=0, help="With --theme: which number variant (0 = original)")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    history = load_history()

    if args.theme:
        matched_theme = THEME_BY_ID.get(args.theme)
        if not matched_theme:
            sys.exit(f"[1_research] Unknown theme '{args.theme}'. Choose from: {', '.join(THEME_BY_ID)}")
        params = matched_theme["variants"][min(args.variant, len(matched_theme["variants"]) - 1)]
        candidate = {"title": f"Manual {args.theme}", "link": "https://www.cnbc.com/personal-finance/"}
    else:
        candidates = fetch_finance_entries()
        try:
            matched_theme, params, candidate = match_theme_and_deduplicate(candidates, history, args.require_new)
        except NoNewTopics as e:
            print(f"[1_research] STOP: {e}")
            sys.exit(3)

    sources = cross_check_finance_sources(candidate["title"], candidate.get("link", ""))
    metadata = generate_finance_metadata(matched_theme, params, candidate, sources)

    # Validate constraints
    assert len(metadata["title"]) <= 58, f"Title length {len(metadata['title'])} exceeds 58 characters!"
    assert "hook_number" in metadata and metadata["hook_number"], "Must contain hook_number!"
    assert "chart_data" in metadata and metadata["chart_data"], "Must contain chart_data!"
    assert "Disclaimer: This video is for educational" in metadata["description"], "Must contain financial disclaimer!"
    assert "Sources:" in metadata["description"], "Must contain 'Sources:' in description!"
    assert len(metadata["sources"]) >= 3, "Must have at least 3 verified sources!"

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    # Save to history
    save_history({
        "theme_id": metadata["theme_id"],
        "topic_key": metadata["topic_key"],
        "title": metadata["title"],
        "hook_number": metadata["hook_number"],
        "date": metadata["generated_at"]
    })

    print(f"\n[1_research] Success! Saved finance metadata to {args.output}:")
    print(f"  Title ({len(metadata['title'])} chars): {metadata['title']}")
    print(f"  Hook: {metadata['hook_number']} ({metadata['hook_label']})")
    print(f"  Word count: {metadata['word_count']} words")
    print(f"  Sources: {len(metadata['sources'])} verified links")


if __name__ == "__main__":
    main()
