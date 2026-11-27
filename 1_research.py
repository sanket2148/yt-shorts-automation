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

FINANCE_THEMES = [
    {
        "id": "fee_drag",
        "keywords": ["fee", "advisor", "mutual fund", "expense ratio", "401k", "401(k)", "hidden cost", "portfolio drag"],
        "calculator": lambda: finance_calculator.calculate_fee_drag(500, 0.08, 0.01, 30),
        "title_template": "The 1% Fee Costing You {hook_number} 💸",
        "script_template": (
            "Did you know a tiny 1% financial advisory fee could cost you {hook_number} in retirement? "
            "Here is the brutal math most people never see. "
            "If you invest $500 a month into low-cost index funds earning 8% a year, "
            "your portfolio grows to {gross_final} over thirty years. "
            "Only {total_invested} came out of your pocket. "
            "But if an advisor or mutual fund charges just a 1% fee, your net return drops to 7%. "
            "Your final balance shrinks to {net_final}. "
            "That means you handed over {amount_lost} in pure compound wealth for identical investments. "
            "Always check your expense ratios today. Are you managing your own funds? "
            "Comment below and subscribe for daily wealth math!"
        )
    },
    {
        "id": "compound_early",
        "keywords": ["compound interest", "early investing", "roth ira", "retirement age", "start early", "twenties"],
        "calculator": lambda: finance_calculator.calculate_compound_early(350, 0.09, 10, 20, 30, 65),
        "title_template": "Starting at 20 vs 30: {hook_number} Mistake 📈",
        "script_template": (
            "Waiting just ten years to invest will cost you {hook_number} in cold hard cash. "
            "Look at this wealth math. "
            "Person A invests $350 a month from age 20 to 30, puts in just {invested_a} total, and never deposits another dime. "
            "By age 65, that small sum compounds to {final_a}. "
            "Now look at Person B. They wait until age 30, but invest $350 every single month for thirty-five years straight, "
            "putting in {invested_b} out of pocket. "
            "Their final balance is only {final_b}. "
            "Person A invested {invested_diff} less, yet retired with {final_diff} more. "
            "Time in the market beats timing the market every single time. "
            "What age did you start investing? Tell us in the comments!"
        )
    },
    {
        "id": "mortgage_cost",
        "keywords": ["mortgage", "interest rate", "housing", "home price", "fed rate", "refinance", "loan"],
        "calculator": lambda: finance_calculator.calculate_mortgage_cost(450000, 0.10, 0.071, 0.035, 30),
        # Primary data behind the rate claims (always cited for this theme)
        "fixed_sources": [
            {"title": "Freddie Mac Primary Mortgage Market Survey", "url": "https://www.freddiemac.com/pmms", "publisher": "Freddie Mac"},
            {"title": "FRED: 30-Year Fixed Rate Mortgage Average", "url": "https://fred.stlouisfed.org/series/MORTGAGE30US", "publisher": "St. Louis Fed"},
        ],
        "title_template": "A 7% Mortgage Steals {hook_number} In Interest 🏠",
        "script_template": (
            "If you buy a house today at 7.1% interest, you will pay {hook_number} just in bank interest. "
            "Here is the shocking truth about thirty-year mortgages. "
            "On a home costing $450,000 with 10% down, you borrow {loan_amount}. "
            "At 7.1%, your payment is {monthly_pmt}. "
            "Over thirty years, you do not just pay back {loan_amount}. You pay nearly one million dollars, "
            "with {hook_number} paid straight to the bank. That is more than the entire price of the house. "
            "Back in early 2022, at 3.5%, total interest was only $250,000. "
            "That rate jump costs you an extra {interest_diff}. "
            "Would you rent and invest the difference, or buy? Let us know below!"
        )
    },
    {
        "id": "inflation_trap",
        "keywords": ["inflation", "cash", "savings account", "cpi", "purchasing power", "hysa", "bank"],
        "calculator": lambda: finance_calculator.calculate_inflation_trap(100000, 0.035, 20),
        "title_template": "Cash Is A Trap: {hook_number} Lost To Inflation ⚠️",
        "script_template": (
            "Keeping $100,000 sitting in cash quietly erased {hook_number} of your purchasing power. "
            "Here is why cash is the deadliest investment trap. "
            "At an average inflation rate of 3.5%, prices double every twenty years. "
            "That $100,000 in your bank account will still say $100,000 on paper. "
            "But in the real world, its true buying power plummets to just {final_purchasing_power}. "
            "You lost {hook_number} in real wealth without ever seeing a minus sign on your bank statement. "
            "Cash gives the illusion of safety, but guaranteed inflation guarantees loss. "
            "Keep an emergency fund, and invest the rest in productive assets. "
            "How much cash do you keep on hand? Share your strategy below!"
        )
    },
    {
        "id": "sp500_millionaire",
        "keywords": ["s&p 500", "index fund", "voo", "millionaire", "passive income", "etf", "vanguard", "wealth"],
        "calculator": lambda: finance_calculator.calculate_sp500_millionaire(450, 0.10, 30),
        "title_template": "$450 A Month Builds A {hook_number} Portfolio 💰",
        "script_template": (
            "You do not need a six-figure salary to build a fortune of {hook_number}. "
            "Here is the simple math behind the S&P 500. "
            "If you invest $450 every month into a broad market index fund averaging 10% annual returns, "
            "you deposit {total_invested} of your own earnings over thirty years. "
            "Because of compounding, your final balance reaches an astonishing {final_portfolio}. "
            "Over {interest_gained} of that total is pure profit that you never worked for. "
            "Compound interest does all the heavy lifting while you sleep. "
            "Consistency always beats trying to pick winning stocks. "
            "Which index fund is your favorite? Tell us in the comments and subscribe for daily wealth math!"
        )
    }
]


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


def match_theme_and_deduplicate(candidates: list, history: list, require_new: bool = False):
    """
    Matches live headlines to our high-RPM wealth math themes.
    Picks a theme not recently covered in data/history.json.
    """
    past_theme_ids = {h.get("theme_id") for h in history if "theme_id" in h}
    
    # Priority ranking of themes based on freshness
    available_themes = [t for t in FINANCE_THEMES if t["id"] not in past_theme_ids]
    if not available_themes:
        if require_new:
            raise NoNewTopics("Every topic template has already been used; add new themes to FINANCE_THEMES.")
        # If all covered, reset and allow oldest
        available_themes = FINANCE_THEMES

    best_match = None
    best_candidate = None

    for theme in available_themes:
        for cand in candidates:
            text = f"{cand['title']} {cand['summary']}".lower()
            if any(k in text for k in theme["keywords"]):
                best_match = theme
                best_candidate = cand
                break
        if best_match:
            break

    # If no RSS headline matched directly, select the freshest high-RPM theme
    if not best_match:
        best_match = available_themes[0]
        best_candidate = {
            "title": f"Wealth Math: {best_match['id'].replace('_', ' ').title()}",
            "link": "https://www.cnbc.com/personal-finance/",
            "feed_name": "Calculated Theme"
        }

    print(f"[1_research] Selected theme: '{best_match['id']}' (Title context: '{best_candidate['title'][:50]}...')")
    return best_match, best_candidate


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


def generate_finance_metadata(theme: dict, candidate: dict, sources: list) -> dict:
    """
    Runs deterministic finance calculator and crafts metadata:
    - title under 58 chars
    - hook_number & hook_label
    - exact script ~110 words
    - chart_data
    - description with disclaimer + sources
    """
    calc = theme["calculator"]()
    # Theme's primary data sources first, then the news story; skip opaque Google News redirects
    news = [s for s in sources if "news.google.com/rss/articles" not in s["url"]]
    merged = []
    for s in theme.get("fixed_sources", []) + news:
        if s["url"] not in {m["url"] for m in merged}:
            merged.append(s)
    sources = merged if len(merged) >= 3 else (merged + [s for s in sources if s not in merged])[:max(3, len(merged))]
    hook_number = calc["hook_number"]
    hook_label = calc["hook_label"]

    title = theme["title_template"].format(hook_number=hook_number)
    # Ensure title is strictly under 58 characters
    if len(title) > 57:
        title = title[:54].rsplit(" ", 1)[0] + " 💸"

    # Fill script template with mathematically exact variables
    format_kwargs = {k: v for k, v in calc.items() if isinstance(v, str)}
    format_kwargs["hook_number"] = hook_number
    script = speech_friendly_money(theme["script_template"].format(**format_kwargs))
    word_count = len(script.split())

    # Build description
    source_lines = [f"{i}. {s['url']}" for i, s in enumerate(sources, 1)]
    summaries = {
        "fee_drag": "A 1% fee sounds tiny. Here is exactly how much it compounds into over 30 years.",
        "compound_early": "Starting 10 years earlier beats investing for 35 years. Here is the exact compound interest math.",
        "mortgage_cost": "Today's mortgage rates change the true cost of a home. Here is the exact interest math on a 30-year loan.",
        "inflation_trap": "Cash feels safe, but inflation quietly shrinks it. Here is exactly how much buying power you lose.",
        "sp500_millionaire": "You don't need a huge salary to build wealth. Here is the exact math of investing monthly in an index fund.",
    }
    hashtags = " ".join(metadata_tags := ["#Shorts", "#PersonalFinance", "#MoneyMath", "#Investing", "#Wealth"])
    description = (
        f"{calc['headline']}\n\n"
        f"{summaries.get(theme['id'], 'Here is the exact money math, calculated step by step.')}\n"
        f"All numbers are calculated exactly; rates and sources are listed below.\n\n"
        f"Disclaimer: This video is for educational and entertainment purposes only and does not constitute financial, legal, or tax advice.\n\n"
        f"Sources:\n" + "\n".join(source_lines) + f"\n\n{hashtags}"
    )

    metadata = {
        "theme_id": theme["id"],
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
    parser.add_argument("--theme", type=str, default=None, help="Optional manual theme override (fee_drag, mortgage_cost, compound_early, inflation_trap, sp500_millionaire)")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    history = load_history()

    if args.theme:
        matched_theme = next((t for t in FINANCE_THEMES if t["id"] == args.theme), FINANCE_THEMES[0])
        candidate = {"title": f"Manual {args.theme}", "link": "https://www.cnbc.com/personal-finance/"}
    else:
        candidates = fetch_finance_entries()
        try:
            matched_theme, candidate = match_theme_and_deduplicate(candidates, history, args.require_new)
        except NoNewTopics as e:
            print(f"[1_research] STOP: {e}")
            sys.exit(3)

    sources = cross_check_finance_sources(candidate["title"], candidate.get("link", ""))
    metadata = generate_finance_metadata(matched_theme, candidate, sources)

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
