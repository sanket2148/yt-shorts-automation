# True money stories ("tales") — the format

Each tale is ONE JSON object. The daily robot turns it into a ~40-second Tall Tale 3D video:
cartoon characters in a small 3D town + an office with a counter and a "banker" (the money person:
bank clerk, lottery office, pizza shop owner, casino... the set's sign says which).

## Rules for the story

- A REAL, well-documented event. Every fact and number must come from a reputable source
  (major newspaper, court record, official site, Wikipedia only when it cites a primary source).
  If sources disagree, use the most conservative number and say "about" / "over".
- No unproven accusations. Crimes only when there was a conviction or an admission; say "was convicted of".
  Avoid stories about private people that rest on tabloid claims.
- Exactly 10 lines, 95–125 words total, each line at most 16 words. Simple spoken English, talk to "you".
- Line 0 = HOOK: the most shocking fact with a number ("He paid 10,000 Bitcoin for two pizzas.").
- Lines 1–7: the story, one picture per line, a twist around line 5–7.
- Line 8: the money math lesson for the viewer (compound interest, patience, fees, too-good-to-be-true...).
- Line 9: a half sentence that runs straight back into line 0 so the video loops
  (e.g. "...and that's how a man paid" -> "10,000 Bitcoin for two pizzas.").
- Numbers: write money as $41 / $1.2 million / $690 million, percents as 6%, years as 2010.
  Mark the ONE word in a line where its card should slap on with ^ right before it: "worth ^$41 at the time".
  The ^ word must be the first word of the number (the "$41" token).
- Any number you calculate yourself (e.g. "worth $690 million at the 2021 peak") must be in "math" with the
  exact expression, so it can be re-checked by a script. Never use today's live prices: use a dated figure.

## Cast

- "hero": the main person. One of: man, woman, oldman, oldwoman, geek
- "other": a second person in the story (buyer, friend, partner, victim...) or the same choices; required
  because two shots ("fence", "fence_react", "end") show two people.
- "banker": always there, behind the office counter.

## Shots (one per line, "shot" field)

| shot | what you see | uses | card? |
|---|---|---|---|
| fence | hero (left) and other (right) at a fence, both waving | — | yes, big, top |
| counter | hero at the office counter hands over a `prop`, banker grins | prop | NO |
| banker | close-up of the banker | mood | yes |
| home | `who` close-up in front of a blue house | who, mood | yes |
| home2 | `who` close-up in front of a yellow house | who, mood | yes |
| banker_laugh | banker laughs, fanning cash | — | yes |
| banker_sad | banker sulks over one small bill | — | yes |
| pan | camera pans from hero to `other`, who waves a `prop` | prop | NO |
| counter_stack | `who` slams a stack of cash on the counter, banker sweats | who | yes |
| fence_react | both at the fence: `who` laughs, the other one gapes | who | yes, big |
| cash | `who` fans out cash, camera pushes in | who | NO |
| end | camera pulls back from both; two cards side by side | cards [left, right] | 2 cards |

- who: "hero" | "other"
- mood: neutral, smug, happy, laugh, shock, worried, angry, sad, sly, proud, tired, dizzy, joy (joy = jumping)
- prop: card, cash, stack, cup, key, ticket, letters, purse, parcels, stamp, bill, paper:<TEXT up to 6 chars>,
  book:<TEXT up to 6 chars>, sign:<TEXT up to 6 chars>
- Line 9 must use shot "end". Use at least 6 different shots. Don't use the same shot twice in a row.
- card = {"label": "up to 18 chars, CAPS", "value": "short: $41, 10,000 BTC, 1945, $8 MILLION", "color": "red|green|gold"}
  red = loss/cost, green = gain, gold = the big number. A line with a card must contain a ^ marker.
  At most 7 lines with cards.

## JSON

```json
{
  "id": "pizza_bitcoin",
  "title": "He Paid 10,000 Bitcoin For 2 Pizzas 🍕",
  "hero": "geek", "other": "man",
  "set": {"sign": "PIZZA PALACE", "counter": "ORDERS", "poster": ["!HOT", "PIZZA"], "wall": "#7A2E2E"},
  "lines": [
    {"text": "In 2010, a man paid ^10,000 Bitcoin for two pizzas.", "shot": "home", "who": "hero", "mood": "happy",
     "card": {"label": "TWO PIZZAS", "value": "10,000 BTC", "color": "gold"}},
    "... 8 more ...",
    {"text": "and that's how a programmer paid", "shot": "end",
     "cards": [{"label": "HE PAID", "value": "10,000 BTC", "color": "red"}, {"label": "2021 PEAK", "value": "$690M", "color": "gold"}]}
  ],
  "math": [{"what": "10,000 BTC at the Nov 2021 peak (~$69,000)", "expr": "10000*69000", "shown": "$690 million"}],
  "facts": [{"claim": "Laszlo Hanyecz paid 10,000 BTC for two Papa John's pizzas on May 22, 2010",
             "source": "https://...", "quote": "short supporting quote from the page"}],
  "description": "2-3 sentences + 'Sources:' list is added automatically",
  "tags": ["bitcoin", "money story", "..."]
}
```

- sign: up to 14 chars CAPS; counter: up to 10 chars; poster: two short words, the first may start with "!"
  (red); wall: a dark hex colour.
- title: at most 55 characters including one emoji at the end, curiosity-first, a real number in it.

---

# Format 2: the six-beat story (~60 s)  — `"format": 2`

Why: our analytics (Dec 7, 2026) showed viewers stay for the hook (~5 s) and then half of them leave in seconds
6-13, during a slow setup. The viral true-story Shorts (e.g. Ricks Clips) run ~60 s with a fixed six-beat
structure. Format 2 copies the STRUCTURE (never another channel's stories or look).

Format-2 rewrites live in `data/tales/tales_v2.json`; an entry there replaces the tales.json tale with the same
id. Keep `"verified": false` until a test render was reviewed, then set it to true.

- 13-20 lines, 160-220 words, each line at most 16 words. Voice speed 1.12 (~3.2 words/s), no music.
- Every line has `"beat"`, in this order:
  | beat | lines | what |
  |---|---|---|
  | hook | exactly 1 (line 0) | something strange, the REASON hidden ("When this janitor died, his town learned his secret.") |
  | setup | 1-3 | who, where, one exact number |
  | mocker | 1-2, must appear by line 3 | someone doubts/laughs (banker_laugh, fence_react) — keep the narration factual |
  | twist | 3+ | it gets stranger, each line a new fact |
  | yousee | 1-3, one starts "You see," | the trick explained with an everyday example |
  | payoff | the last line | the BIGGEST reveal, shot "end" with 2 cards. No lesson, no "subscribe": it just ends and loops |
- Mocker lines may sit between setup lines; all other beats keep the order above.
- No "Lesson:" lines and no calls to subscribe (the checker refuses them).
- Shots: same table as above; at least 8 different shots, "end" only on the last line, max 9 cards.
- Title: curiosity-first, the answer hidden ("Why Pepsi Got Sued Over a Fighter Jet"). A number is optional.
- The engine adds a hard punch-in half way through every line longer than 2.4 s (picture changes ~every 2 s).
- Facts: every claim still needs a source quote in "facts"; write "about"/"over" when sources round.
