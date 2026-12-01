"""
stories.py - Sam vs Jo story scripts for the Tall Tale 3D videos (one per theme in topics.py).

Every story is exactly 10 lines, one per beat of talltale/src/shots.js:
  0 intro (both)   1 Sam's choice   2 Sam's number   3 Sam's result
  4 Jo's choice    5 Jo's number    6 Jo's result    7 the gap (gold card)
  8 the lesson     9 the question (Sam card vs Jo card)
Write numbers with $ and % (the voice step speaks them; captions show them as digits).
Mark the token where a card should slap on with ^ (e.g. "^$3,322").
Spoken money is rounded ("about $208,000"); the cards on screen show the exact figure.
All numbers come from finance_calculator.py via topics.py - nothing is typed in by hand.
"""

import finance_calculator as fc


def num(s) -> float:
    """'$3,322' / '$286/MO' / '7.1%' -> float"""
    return float(str(s).replace("$", "").replace(",", "").replace("/MO", "").replace("%", ""))


def exact(x: float) -> str:
    return f"${x:,.0f}"


def say(x: float) -> str:
    """Money the way the narrator says it: exact under $10k, rounded above (with 'about')."""
    if x >= 1_000_000:
        r = round(x / 1_000_000, 2)
        s = f"${r:.2f}".rstrip("0").rstrip(".") + "M"
        return ("about " if abs(r * 1_000_000 - x) >= 1 else "") + s
    if x >= 10_000:
        r = round(x, -3)
        return ("about " if abs(r - x) >= 1 else "") + f"${r:,.0f}"
    return f"${x:,.0f}"


def card(label, value, color):
    return {"label": label, "value": value, "color": color}


P = fc._pct


def fee_drag(p, c):
    lost, gross, net = num(c["amount_lost"]), num(c["gross_final"]), num(c["net_final"])
    ret = P(p["annual_return"])
    return dict(
        sign="FRIENDLY FUNDS", counter="ADVISOR", poster=["!FEES?", "DON'T", "WORRY"], prop="paper", paperText="FUND",
        lines=[
            f"One tiny {P(p['fee_pct'])} fee secretly drains ^{say(lost)} out of Sam's retirement.",
            f"Sam and Jo both invest ${p['monthly_contrib']:,.0f} a month for {p['years']} years.",
            f"Sam picks an advisor charging ^{P(p['fee_pct'])} a year. Sounds harmless, right?",
            f"After {p['years']} years, Sam ends up with ^{say(net)}.",
            "But Jo picks a low-cost index fund with almost no fee.",
            f"Same money, same market, earning ^{ret} a year.",
            f"After {p['years']} years, Jo ends up with ^{say(gross)}.",
            f"That tiny fee quietly cost Sam ^{say(lost)}.",
            "Check your expense ratio before it compounds against you.",
            "Same market, same savings, which is exactly why",
        ],
        o=dict(hook=card("HIDDEN FEE LOSS", exact(lost), "red"),
               sam_number=card("YEARLY FEE", P(p["fee_pct"]), "red"), sam_result=card("SAM ENDS WITH", exact(net), "red"),
               jo_number=card("JO EARNS", f"{ret}/YR", "green"), jo_result=card("JO ENDS WITH", exact(gross), "green"),
               gap=card("THE FEE COST", exact(lost), "gold"),
               cta_sam=card("SAM", exact(net), "red"), cta_jo=card("JO", exact(gross), "green")),
    )


def compound_early(p, c):
    ia, ib, fa, fb, diff = (num(c[k]) for k in ("invested_a", "invested_b", "final_a", "final_b", "final_diff"))
    m = f"${p['monthly_contrib']:,.0f}"
    return dict(
        sign="CITY BROKERAGE", counter="INVEST", poster=["!START", "TODAY"], prop="cash",
        lines=[
            f"Jo invests less than half as long as Sam, and retires ^{say(diff)} richer.",
            f"Sam waits until 30, then invests {m} every month until 65.",
            f"In total, Sam puts in ^{say(ib)} of his own money.",
            f"Earning {P(p['annual_return'])} a year, Sam retires with ^{say(fb)}.",
            f"Jo starts at 20 with the same {m} a month.",
            f"She stops at 30, putting in just ^{say(ia)} total.",
            f"She never adds another dime, and hits ^{say(fa)}.",
            f"Jo put in way less, and still ends up ^{say(diff)} ahead.",
            "Time in the market beats starting bigger later.",
            "Waiting ten years costs more than you think, because",
        ],
        o=dict(hook=card("JO FINISHES AHEAD", exact(diff), "gold"),
               sam_number=card("SAM PUTS IN", exact(ib), "red"), sam_result=card("SAM RETIRES WITH", exact(fb), "red"),
               jo_number=card("JO PUTS IN", exact(ia), "green"), jo_result=card("JO RETIRES WITH", exact(fa), "green"),
               gap=card("JO IS AHEAD BY", exact(diff), "gold"),
               cta_sam=card("SAM", exact(fb), "red"), cta_jo=card("JO", exact(fa), "green")),
    )


def mortgage_cost(p, c):
    hi, lo, diff, loan = num(c["hook_number"]), num(c["interest_low"]), num(c["interest_diff"]), num(c["loan_amount"])
    return dict(
        sign="HOME LOANS INC.", counter="MORTGAGES", poster=["!BUY", "NOW!"], prop="key",
        lines=[
            f"One mortgage rate jump quietly costs Sam an extra ^{say(diff)}.",
            f"Sam and Jo both buy the same ${p['home_price']:,.0f} house, borrowing {say(loan)}.",
            f"Sam locks in ^{P(p['rate_high'])} for thirty years.",
            f"Over the loan, he pays ^{say(hi)} in pure interest.",
            "Jo bought the exact same house back in early 2022.",
            f"Her mortgage rate was just ^{P(p['rate_low'])}.",
            f"So she pays only ^{say(lo)} in interest.",
            f"That rate gap costs Sam an extra ^{say(diff)}.",
            "Refinancing when rates drop can save hundreds of thousands.",
            "Same exact house, same loan, and that is why",
        ],
        o=dict(hook=card("EXTRA INTEREST", exact(diff), "red"),
               sam_number=card("SAM'S RATE", P(p["rate_high"]), "red"), sam_result=card("INTEREST PAID", exact(hi), "red"),
               jo_number=card("JO'S RATE", P(p["rate_low"]), "green"), jo_result=card("INTEREST PAID", exact(lo), "green"),
               gap=card("RATE GAP COSTS", exact(diff), "gold"),
               cta_sam=card("SAM PAYS", exact(hi), "red"), cta_jo=card("JO PAYS", exact(lo), "green")),
    )


def inflation_trap(p, c):
    left, lost = num(c["final_purchasing_power"]), num(c["hook_number"])
    cash = f"${p['cash_amount']:,.0f}"
    return dict(
        sign="SAFE & SOUND BANK", counter="DEPOSITS", poster=["!CASH", "IS KING?"], prop="cash",
        lines=[
            f"Leaving {cash} safe in cash quietly destroys ^{say(lost)} of buying power.",
            "Sam keeps every dollar sitting idle in a checking drawer.",
            f"Meanwhile, prices rise about ^{P(p['inflation_rate'])} every year.",
            f"After {p['years']} years, his cash only buys what ^{say(left)} buys today.",
            "Jo keeps an emergency fund, and invests the rest.",
            "Her money keeps growing, while prices keep climbing.",
            "Over long stretches, investing has beaten inflation.",
            f"Sam's safe cash quietly lost ^{say(lost)} of real value.",
            "Cash feels safe, but inflation silently taxes idle money.",
            "Inflation never takes a day off, which is why",
        ],
        o=dict(hook=card("LOST TO INFLATION", exact(lost), "red"),
               sam_number=card("INFLATION", f"{P(p['inflation_rate'])}/YR", "red"),
               sam_result=card(f"{cash} IS WORTH", exact(left), "red"),
               jo_number=None, jo_result=None,
               gap=card("SAM LOST", exact(lost), "gold"),
               cta_sam=card("SAM'S CASH", exact(left), "red"), cta_jo=None),
    )


def sp500_millionaire(p, c):
    inv, fin, gain = num(c["total_invested"]), num(c["final_portfolio"]), num(c["interest_gained"])
    m = f"${p['monthly_contrib']:,.0f}"
    return dict(
        sign="CITY BROKERAGE", counter="INDEX FUNDS", poster=["!S&P 500", "INDEX"], prop="cash",
        lines=[
            f"Sam saves {m} a month and falls short, while Jo builds ^{say(fin)}.",
            "Sam keeps every dollar tucked safely in a drawer at home.",
            f"Every month, another ^{m} sits earning zero.",
            f"After {p['years']} years, Sam only has ^{say(inv)}.",
            f"Jo puts that exact same {m} into an S&P 500 index fund.",
            f"Historically, it has averaged around ^{P(p['annual_return'])} a year.",
            f"After {p['years']} years, Jo could have ^{say(fin)}.",
            f"That is ^{say(gain)} more than Sam, from compound growth alone.",
            "Past returns are not guaranteed, but compounding does the heavy lifting.",
            "Where you park that monthly cash decides everything, because",
        ],
        o=dict(hook=card(f"SAME {m}/MO", exact(fin), "gold"),
               sam_number=card("SAM SAVES", f"{m}/MO", "red"), sam_result=card("SAM HAS", exact(inv), "red"),
               jo_number=card("AVERAGE RETURN", f"{P(p['annual_return'])}/YR", "green"), jo_result=card("JO COULD HAVE", exact(fin), "green"),
               gap=card("GROWTH ALONE", exact(gain), "gold"),
               cta_sam=card("SAM", exact(inv), "red"), cta_jo=card("JO", exact(fin), "green")),
    )


def credit_card_trap(p, c):
    il, ih, sv = num(c["interest_low"]), num(c["interest_high"]), num(c["saved"])
    return dict(
        sign="MEGA CARD CO.", counter="CARD PAYMENTS", poster=[f"{P(p['apr'])} APR", "!PAY THE", "!MINIMUM", "IT'S EASY"], prop="card",
        lines=[
            f"Paying the credit card minimum traps Sam in ^{say(il)} of interest.",
            f"Sam and Jo both owe ${p['balance']:,.0f}. Sam pays ${p['pay_low']:,.0f} a month.",
            f"But his card charges ^{P(p['apr'])} interest.",
            f"It takes him {c['time_low']}, and ^{say(il)} in interest, to clear it.",
            "Jo has the exact same card, and the exact same debt.",
            f"But she pays ^${p['pay_high']:,.0f} a month instead.",
            f"She is debt-free in {c['time_high']}, paying only ^{say(ih)} in interest.",
            f"That extra ${p['pay_high'] - p['pay_low']:,.0f} a month saves her ^{say(sv)}.",
            "Banks love minimum payments because the interest drags on for years.",
            "One small change each month saves a fortune, because",
        ],
        o=dict(hook=card("MINIMUM TRAP", exact(il), "red"),
               sam_number=card("INTEREST RATE", P(p["apr"]), "red"), sam_result=card("INTEREST PAID", exact(il), "red"),
               jo_number=card("JO PAYS", f"${p['pay_high']:,.0f}/MO", "green"), jo_result=card("INTEREST PAID", exact(ih), "green"),
               gap=card("SHE SAVES", exact(sv), "gold"),
               cta_sam=card("SAM PAID", exact(il), "red"), cta_jo=card("JO PAID", exact(ih), "green")),
    )


def car_loan_term(p, c):
    ps, pl, i_s, i_l, d = (num(c[k]) for k in ("pmt_short", "pmt_long", "interest_short", "interest_long", "interest_diff"))
    return dict(
        sign="SUPER AUTO LOANS", counter="FINANCING", poster=["!LOW", "MONTHLY", "PAYMENTS"], prop="key",
        lines=[
            f"That lower monthly car payment quietly costs Sam an extra ^{say(d)}.",
            f"Sam and Jo buy the same ${p['principal']:,.0f} car. Sam picks {p['long_months']} months.",
            f"Just ^{exact(pl)} a month. What a deal, right?",
            f"But over {p['long_months']} months, he pays ^{say(i_l)} in interest.",
            f"Jo picks a {p['short_months']} month loan instead.",
            f"Her payment is higher, ^{exact(ps)} a month.",
            f"But she pays only ^{say(i_s)} in interest.",
            f"Sam's smaller payment cost him an extra ^{say(d)}.",
            "Dealers push long loans to hide the real price tag.",
            "Always check the total interest first, otherwise",
        ],
        o=dict(hook=card("CAR LOAN TRAP", exact(d), "red"),
               sam_number=card("SAM PAYS", f"{exact(pl)}/MO", "red"), sam_result=card("INTEREST PAID", exact(i_l), "red"),
               jo_number=card("JO PAYS", f"{exact(ps)}/MO", "green"), jo_result=card("INTEREST PAID", exact(i_s), "green"),
               gap=card("LONGER LOAN COST", exact(d), "gold"),
               cta_sam=card("SAM PAID", exact(i_l), "red"), cta_jo=card("JO PAID", exact(i_s), "green")),
    )


def latte_factor(p, c):
    mo, spent, fv = num(c["monthly"]), num(c["spent"]), num(c["fv"])
    dly = f"${p['daily']:,.0f}"
    return dict(
        sign="FANCY COFFEE CO.", counter="ORDER HERE", poster=["!TREAT", "YOURSELF"], prop="cup",
        lines=[
            f"Sam's {dly} daily coffee habit actually costs him ^{say(fv)}.",
            f"Sam and Jo both have {dly} a day. Sam buys fancy coffee daily.",
            f"That is about ^{exact(mo)} a month, gone.",
            f"Over {p['years']} years, he spends ^{say(spent)} on coffee.",
            f"Jo makes coffee at home, and invests her {dly} a day.",
            f"Her money earns about ^{P(p['annual_return'])} a year.",
            f"After {p['years']} years, it grows to ^{say(fv)}.",
            f"So Sam's daily coffee really cost him ^{say(fv)}.",
            "You do not have to quit coffee, just see the opportunity cost.",
            "It is never just a small daily purchase, because",
        ],
        o=dict(hook=card("REAL COFFEE COST", exact(fv), "red"),
               sam_number=card("COFFEE COSTS", f"{exact(mo)}/MO", "red"), sam_result=card("SAM SPENT", exact(spent), "red"),
               jo_number=card("JO EARNS", f"{P(p['annual_return'])}/YR", "green"), jo_result=card("JO HAS", exact(fv), "green"),
               gap=card("THE REAL COST", exact(fv), "gold"),
               cta_sam=card("SAM SPENT", exact(spent), "red"), cta_jo=card("JO HAS", exact(fv), "green")),
    )


def employer_match(p, c):
    yearly, fv = num(c["yearly_match"]), num(c["fv"])
    return dict(
        sign="ACME CORP. HR", counter="BENEFITS", poster=["401(K)", "!FREE", "!MONEY"], prop="paper", paperText="401(K)",
        lines=[
            f"Skipping one job checkbox costs Sam ^{say(fv)} in free retirement money.",
            f"Sam and Jo earn ${p['salary']:,.0f}. Their job matches {P(p['match_rate'])} up to {P(p['match_cap'])}.",
            f"Sam skips it. That is ^{exact(yearly)} a year he leaves behind.",
            f"Over {p['years']} years, Sam gets ^$0 from the match.",
            "Jo signs up, and saves enough to get the full match.",
            f"That is ^{exact(yearly)} of free money, every single year.",
            f"Invested at {P(p['annual_return'])}, her match alone grows to ^{say(fv)}.",
            f"Skipping the match cost Sam ^{say(fv)}.",
            "An employer match is an instant return you will not find anywhere else.",
            "Never leave free pay on the table, because",
        ],
        o=dict(hook=card("FREE MONEY LOST", exact(fv), "red"),
               sam_number=card("SAM MISSES", f"{exact(yearly)}/YR", "red"), sam_result=card("SAM GETS", "$0", "red"),
               jo_number=card("FREE EACH YEAR", exact(yearly), "green"), jo_result=card("JO'S MATCH GREW TO", exact(fv), "green"),
               gap=card("SKIPPING COST", exact(fv), "gold"),
               cta_sam=card("SAM", "$0", "red"), cta_jo=card("JO", exact(fv), "green")),
    )


def student_loan_extra(p, c):
    pmt, i_std, i_x, sv = num(c["pmt"]), num(c["interest_std"]), num(c["interest_extra"]), num(c["saved"])
    yrs = (p["years"] * 12 - int(c["months_saved"])) / 12
    return dict(
        sign="STUDENT LOAN CO.", counter="REPAYMENTS", poster=["!10 YEAR", "PLAN"], prop="paper", paperText="LOAN",
        lines=[
            f"Adding just ${p['extra']:,.0f} a month saves Jo ^{say(sv)} on student loans.",
            f"Sam and Jo graduate owing ${p['balance']:,.0f} at {P(p['apr'])} interest.",
            f"Sam pays the standard ^{exact(pmt)} a month.",
            f"Over ten years, that is ^{say(i_std)} in interest.",
            f"Jo pays the same, plus an extra ${p['extra']:,.0f} a month.",
            f"She is debt-free in ^{c['time_extra']}.",
            f"And she pays only ^{say(i_x)} in interest.",
            f"That extra ${p['extra']:,.0f} a month saves her ^{say(sv)}.",
            "Every extra dollar goes straight to principal, not bank interest.",
            "Same exact degree, same loan, and that is how",
        ],
        o=dict(hook=card("INTEREST SAVED", exact(sv), "green"),
               sam_number=card("SAM PAYS", f"{exact(pmt)}/MO", "red"), sam_result=card("INTEREST PAID", exact(i_std), "red"),
               jo_number=card("PAID OFF IN", f"{yrs:.1f} YRS", "green"), jo_result=card("INTEREST PAID", exact(i_x), "green"),
               gap=card("SHE SAVES", exact(sv), "gold"),
               cta_sam=card("SAM PAID", exact(i_std), "red"), cta_jo=card("JO PAID", exact(i_x), "green")),
    )


def mortgage_extra_payment(p, c):
    pmt, i_std, sv = num(c["pmt"]), num(c["interest_std"]), num(c["saved"])
    i_x = i_std - sv
    m_x = fc._payoff(p["loan"], p["apr"], fc._payment(p["loan"], p["apr"], p["years"] * 12) + p["extra"])[0]
    return dict(
        sign="HOME LOANS INC.", counter="MORTGAGES", poster=["!30 YEAR", "FIXED"], prop="key",
        lines=[
            f"One small extra house payment saves Jo ^{say(sv)} in bank interest.",
            f"Sam and Jo both take a ${p['loan']:,.0f} mortgage at {P(p['apr'])}.",
            f"Sam pays exactly ^{exact(pmt)}, month after month.",
            f"Over thirty years, he pays ^{say(i_std)} in interest.",
            f"Jo adds just ${p['extra']:,.0f} extra each month, straight to the loan.",
            f"She owns her home in ^{c['time_extra']}.",
            f"And she pays only ^{say(i_x)} in interest.",
            f"That ${p['extra']:,.0f} a month saves her ^{say(sv)}.",
            "Early extra payments wipe out years of front-loaded bank interest.",
            "Every extra dollar cuts years off your debt, and",
        ],
        o=dict(hook=card("SAVED ON MORTGAGE", exact(sv), "green"),
               sam_number=card("SAM PAYS", f"{exact(pmt)}/MO", "red"), sam_result=card("INTEREST PAID", exact(i_std), "red"),
               jo_number=card("PAID OFF IN", f"{m_x / 12:.1f} YRS", "green"), jo_result=card("INTEREST PAID", exact(i_x), "green"),
               gap=card("SHE SAVES", exact(sv), "gold"),
               cta_sam=card("SAM PAID", exact(i_std), "red"), cta_jo=card("JO PAID", exact(i_x), "green")),
    )


def rule_of_72(p, c):
    k = p["doublings"]
    last_age, last_val = c[f"age_{k}"], num(c[f"val_{k}"])
    pr = f"${p['principal']:,.0f}"
    return dict(
        sign="CITY BROKERAGE", counter="INVEST", poster=["RULE", "!OF 72"], prop="cash",
        lines=[
            f"Jo turns {pr} into ^{say(last_val)} without adding a single extra dollar.",
            f"Sam and Jo both get {pr} at age {p['start_age']}. Sam hides it as cash.",
            "He never invests a single dollar of it.",
            f"At age {last_age}, Sam still has just ^{pr}.",
            f"Jo invests hers at {P(p['annual_return'])} a year, and never touches it.",
            f"By the rule of 72, it doubles about every ^{c['step']} years.",
            f"By age {last_age}, Jo's money has grown to ^{say(last_val)}.",
            f"That is ^{say(last_val - p['principal'])} more than Sam.",
            "Divide 72 by your return to see how fast money doubles.",
            "Every doubling gets bigger than the last, which is how",
        ],
        o=dict(hook=card("RULE OF 72", exact(last_val), "gold"),
               sam_number=None, sam_result=card(f"SAM AT {last_age}", pr, "red"),
               jo_number=card("DOUBLES EVERY", f"{c['step']} YRS", "green"), jo_result=card(f"JO AT {last_age}", exact(last_val), "green"),
               gap=card("JO IS AHEAD BY", exact(last_val - p["principal"]), "gold"),
               cta_sam=card("SAM", pr, "red"), cta_jo=card("JO", exact(last_val), "green")),
    )


def hysa_vs_checking(p, c):
    hi, lo, diff = num(c["hi"]), num(c["lo"]), num(c["diff"])
    return dict(
        sign="SAFE & SOUND BANK", counter="ACCOUNTS", poster=["!FREE", "CHECKING"], prop="cash",
        lines=[
            f"Sam leaves ${p['amount']:,.0f} in checking and misses ^{say(diff)} in free interest.",
            "His checking account pays almost nothing while sitting at the bank.",
            f"It earns about ^{P(p['checking_rate'])} a year.",
            f"After {p['years']} years, he has about ^{say(lo)}.",
            "Jo moves hers into a high-yield savings account.",
            f"It pays ^{P(p['hysa_rate'])} a year.",
            f"After {p['years']} years, she has ^{say(hi)}.",
            f"Same money, and Jo earns ^{say(diff)} more.",
            "Rates change, so compare banks and make sure they are insured.",
            "Same cash, zero extra risk, which is why",
        ],
        o=dict(hook=card("MISSED INTEREST", exact(diff), "red"),
               sam_number=card("CHECKING PAYS", P(p["checking_rate"]), "red"), sam_result=card("SAM HAS", exact(lo), "red"),
               jo_number=card("SAVINGS PAYS", P(p["hysa_rate"]), "green"), jo_result=card("JO HAS", exact(hi), "green"),
               gap=card("JO EARNS MORE", exact(diff), "gold"),
               cta_sam=card("SAM", exact(lo), "red"), cta_jo=card("JO", exact(hi), "green")),
    )


def millionaire_by_age(p, c):
    n0, n1, n2 = num(c["need_0"]), num(c["need_1"]), num(c["need_2"])
    a0, a1, a2, ra = int(c["age_0"]), int(c["age_1"]), int(c["age_2"]), p["retire_age"]
    t0, t1 = n0 * 12 * (ra - a0), n1 * 12 * (ra - a1)
    return dict(
        sign="CITY BROKERAGE", counter="INVEST", poster=["!$1M", "CLUB"], prop="cash",
        lines=[
            f"Starting ten years later forces Sam to pay ^{say(t1 - t0)} more for one million.",
            f"Both want a million by {ra}, but Sam waits until age {a1}.",
            f"At {P(p['annual_return'])} a year, he must invest ^{exact(n1)} every month.",
            f"If he waited until {a2}, it would jump to ^{exact(n2)} a month.",
            f"Jo starts at {a0}, ten years earlier than Sam.",
            f"She needs just ^{exact(n0)} a month.",
            f"In total, Jo puts in ^{say(t0)}, while Sam puts in {say(t1)}.",
            f"Starting early saves Jo ^{say(t1 - t0)} of her own money.",
            f"Every ten years you wait, the monthly amount {c['growth_phrase']}.",
            "Every decade you wait makes the bill explode, and",
        ],
        o=dict(hook=card("COST OF WAITING", exact(t1 - t0), "red"),
               sam_number=card(f"STARTING AT {a1}", f"{exact(n1)}/MO", "red"), sam_result=card(f"STARTING AT {a2}", f"{exact(n2)}/MO", "red"),
               jo_number=card(f"STARTING AT {a0}", f"{exact(n0)}/MO", "green"), jo_result=card("JO PUTS IN", exact(t0), "green"),
               gap=card("JO SAVES", exact(t1 - t0), "gold"),
               cta_sam=card("SAM", f"{exact(n1)}/MO", "red"), cta_jo=card("JO", f"{exact(n0)}/MO", "green")),
    )


def four_percent_rule(p, c):
    target, mo = num(c["target"]), num(c["monthly"])
    sp = f"${p['spending']:,.0f}"
    return dict(
        sign="RETIRE WELL CO.", counter="PLANNING", poster=["!4%", "RULE"], prop="paper", paperText="PLAN",
        lines=[
            f"Want {sp} a year without working? Jo's exact target is ^{say(target)}.",
            "Sam has no plan. He just hopes retirement works out.",
            "So he never sets a savings target at all.",
            "His retirement savings so far? ^$0.",
            "Jo uses the 4% rule: multiply yearly spending by 25.",
            f"Her target is ^{say(target)}.",
            f"She invests ^{exact(mo)} a month for {p['years']} years, at {P(p['annual_return'])}.",
            f"Then she can spend about ^{sp} a year.",
            "It is a guideline, not a guarantee, but it turns freedom into math.",
            "Divide your spending by four percent, and if you",
        ],
        o=dict(hook=card("FREEDOM NUMBER", exact(target), "gold"),
               sam_number=None, sam_result=card("SAM HAS", "$0", "red"),
               jo_number=card("JO'S TARGET", exact(target), "green"), jo_result=card("JO INVESTS", f"{exact(mo)}/MO", "green"),
               gap=card("SAFE TO SPEND", f"{sp}/YR", "gold"),
               cta_sam=card("SAM", "$0", "red"), cta_jo=card("JO", exact(target), "green")),
    )


STORIES = {f.__name__: f for f in [fee_drag, compound_early, mortgage_cost, inflation_trap, sp500_millionaire,
                                   credit_card_trap, car_loan_term, latte_factor, employer_match, student_loan_extra,
                                   mortgage_extra_payment, rule_of_72, hysa_vs_checking, millionaire_by_age,
                                   four_percent_rule]}
