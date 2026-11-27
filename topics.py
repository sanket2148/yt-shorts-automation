"""
topics.py - The topic library for 1_research.py.

Each theme is a script + a calculator from finance_calculator.py + a list of VARIANTS (different
amounts, rates, years). Every variant is a different video with different, exactly computed numbers,
so the daily cloud run keeps finding something new without inventing any math.

To add more videos later: add another dict to a theme's "variants" list (or a whole new theme).
The first variant of each theme is the original one (older history entries count as that variant).
"""

import finance_calculator as fc

PCT_KEYS = {"annual_return", "fee_pct", "rate_high", "rate_low", "inflation_rate", "apr", "match_rate",
            "match_cap", "hysa_rate", "checking_rate", "down_pct"}
MONEY_KEYS = {"monthly_contrib", "home_price", "cash_amount", "balance", "pay_low", "pay_high", "principal",
              "daily", "salary", "loan", "extra", "amount", "spending", "target"}


def fmt_param(key, value):
    if key in PCT_KEYS:
        return fc._pct(value)
    if key in MONEY_KEYS:
        return f"${value:,.0f}"
    return str(value)


def variant_key(theme_id: str, params: dict) -> str:
    return theme_id + ":" + ",".join(f"{k}={params[k]}" for k in sorted(params))


THEMES = [
    {
        "id": "fee_drag",
        "keywords": ["fee", "advisor", "mutual fund", "expense ratio", "401k", "401(k)", "hidden cost"],
        "calc": fc.calculate_fee_drag,
        "variants": [
            dict(monthly_contrib=500, annual_return=0.08, fee_pct=0.01, years=30),
            dict(monthly_contrib=1000, annual_return=0.08, fee_pct=0.01, years=30),
            dict(monthly_contrib=500, annual_return=0.08, fee_pct=0.02, years=30),
            dict(monthly_contrib=300, annual_return=0.08, fee_pct=0.015, years=35),
            dict(monthly_contrib=750, annual_return=0.07, fee_pct=0.01, years=30),
            dict(monthly_contrib=400, annual_return=0.09, fee_pct=0.0075, years=40),
        ],
        "extra": lambda p, c: {"p_net_return": fc._pct(p["annual_return"] - p["fee_pct"])},
        "title_template": "The {p_fee_pct} Fee Costing You {hook_number} 💸",
        "script_template": (
            "A tiny {p_fee_pct} fee could cost you {hook_number} by retirement. "
            "Here is the math most people never see. "
            "Invest {p_monthly_contrib} a month into low-cost index funds earning {p_annual_return} a year, "
            "and after {p_years} years your portfolio grows to {gross_final}. "
            "Only {total_invested} came out of your pocket. "
            "But if an advisor or fund charges {p_fee_pct} a year, your return drops to {p_net_return}. "
            "Your final balance shrinks to {net_final}. "
            "You handed over {amount_lost} for the exact same investments. "
            "Check your expense ratios today. Do you know what you pay in fees? "
            "Comment below and subscribe for daily money math!"
        ),
        "summary": "A small yearly fee sounds harmless. Here is exactly how much it compounds into.",
    },
    {
        "id": "compound_early",
        "keywords": ["compound interest", "early investing", "roth ira", "start early", "twenties", "young investors"],
        "calc": fc.calculate_compound_early,
        "variants": [
            dict(monthly_contrib=350, annual_return=0.09),
            dict(monthly_contrib=200, annual_return=0.08),
            dict(monthly_contrib=500, annual_return=0.08),
            dict(monthly_contrib=250, annual_return=0.09),
            dict(monthly_contrib=400, annual_return=0.10),
        ],
        "title_template": "Starting at 20 vs 30: A {hook_number} Gap 📈",
        "script_template": (
            "Waiting just ten years to start investing can cost you {hook_number}. "
            "Look at this math. "
            "Person A invests {p_monthly_contrib} a month from age 20 to 30, puts in just {invested_a}, and never adds another dime. "
            "Earning {p_annual_return} a year, by age 65 that grows to {final_a}. "
            "Person B waits until 30, then invests {p_monthly_contrib} every month for thirty-five years straight, "
            "putting in {invested_b}. "
            "Their final balance is only {final_b}. "
            "Person A invested {invested_diff} less, yet retired with {final_diff} more. "
            "Time in the market beats timing the market. "
            "What age did you start investing? Tell us in the comments!"
        ),
        "summary": "Ten early years can beat thirty-five later ones. Here is the exact compound interest math.",
    },
    {
        "id": "mortgage_cost",
        "keywords": ["mortgage", "housing", "home price", "refinance", "home buyers", "homebuyers"],
        "calc": fc.calculate_mortgage_cost,
        "fixed_sources": [
            {"title": "Freddie Mac Primary Mortgage Market Survey", "url": "https://www.freddiemac.com/pmms", "publisher": "Freddie Mac"},
            {"title": "FRED: 30-Year Fixed Rate Mortgage Average", "url": "https://fred.stlouisfed.org/series/MORTGAGE30US", "publisher": "St. Louis Fed"},
        ],
        "variants": [
            dict(home_price=450000, down_pct=0.10, rate_high=0.071, rate_low=0.035),
            dict(home_price=350000, down_pct=0.10, rate_high=0.065, rate_low=0.035),
            dict(home_price=600000, down_pct=0.20, rate_high=0.065, rate_low=0.035),
            dict(home_price=300000, down_pct=0.05, rate_high=0.07, rate_low=0.035),
            dict(home_price=500000, down_pct=0.20, rate_high=0.06, rate_low=0.035),
        ],
        "title_template": "A {p_rate_high} Mortgage Costs {hook_number} In Interest 🏠",
        "script_template": (
            "Take a thirty-year mortgage at {p_rate_high}, and you will pay {hook_number} just in interest. "
            "Here is the math the bank does not put on the front page. "
            "Buy a {p_home_price} home with {p_down_pct} down, and you borrow {loan_amount}. "
            "Your monthly payment is {pmt_plain}. "
            "Over thirty years you pay back {total_high} in total, "
            "and {hook_number} of that is pure interest. "
            "Back in early 2022, at {p_rate_low}, the same loan cost {interest_low} in interest. "
            "That rate gap adds {interest_diff}. "
            "Extra payments and refinancing when rates drop can cut this down. "
            "Would you rent and invest, or buy? Let us know below!"
        ),
        "summary": "The mortgage rate changes the true cost of a home. Here is the exact interest math on a 30-year loan.",
    },
    {
        "id": "inflation_trap",
        "keywords": ["inflation", "cpi", "purchasing power", "cost of living", "prices rise"],
        "calc": fc.calculate_inflation_trap,
        "fixed_sources": [
            {"title": "BLS Consumer Price Index", "url": "https://www.bls.gov/cpi/", "publisher": "U.S. Bureau of Labor Statistics"},
        ],
        "variants": [
            dict(cash_amount=100000, inflation_rate=0.035, years=20),
            dict(cash_amount=50000, inflation_rate=0.03, years=20),
            dict(cash_amount=25000, inflation_rate=0.03, years=10),
            dict(cash_amount=100000, inflation_rate=0.03, years=30),
            dict(cash_amount=10000, inflation_rate=0.04, years=20),
        ],
        "extra": lambda p, c: {"p_double_years": str(round(72 / (p["inflation_rate"] * 100)))},
        "title_template": "Cash Is A Trap: {hook_number} Lost To Inflation ⚠️",
        "script_template": (
            "Keeping {p_cash_amount} sitting in cash quietly erases {hook_number} of its buying power. "
            "Here is why cash is a sneaky trap. "
            "At {p_inflation_rate} inflation, prices double about every {p_double_years} years. "
            "After {p_years} years, your account still says {p_cash_amount} on paper. "
            "But in the real world, it only buys what {final_purchasing_power} buys today. "
            "You lost {hook_number} in real wealth without ever seeing a minus sign on your statement. "
            "Cash feels safe, but inflation never takes a day off. "
            "Keep an emergency fund, and put the rest to work in a high-yield account or investments. "
            "How much cash do you keep on hand? Share your strategy below!"
        ),
        "summary": "Cash feels safe, but inflation quietly shrinks it. Here is exactly how much buying power you lose.",
    },
    {
        "id": "sp500_millionaire",
        "keywords": ["s&p 500", "index fund", "voo", "millionaire", "etf", "vanguard", "stock market"],
        "calc": fc.calculate_sp500_millionaire,
        "variants": [
            dict(monthly_contrib=450, annual_return=0.10, years=30),
            dict(monthly_contrib=300, annual_return=0.10, years=35),
            dict(monthly_contrib=600, annual_return=0.10, years=25),
            dict(monthly_contrib=200, annual_return=0.10, years=40),
            dict(monthly_contrib=1000, annual_return=0.10, years=20),
        ],
        "title_template": "{p_monthly_contrib} A Month Builds {hook_number} 💰",
        "script_template": (
            "You do not need a six-figure salary to build {hook_number}. "
            "Here is the simple math behind index funds. "
            "Invest {p_monthly_contrib} every month into a broad market index fund. "
            "Historically, the S&P 500 has averaged around {p_annual_return} a year over the long run. "
            "Over {p_years} years, you deposit {total_invested} of your own money. "
            "Thanks to compounding, your balance could reach {final_portfolio}. "
            "That means {interest_gained} is growth you never had to work for. "
            "Past returns are not guaranteed, but consistency beats trying to pick winning stocks. "
            "Which index fund is your favorite? Tell us in the comments and subscribe for daily money math!"
        ),
        "summary": "You don't need a huge salary to build wealth. Here is the exact math of investing monthly in an index fund.",
    },
    {
        "id": "credit_card_trap",
        "keywords": ["credit card", "card debt", "apr", "minimum payment", "consumer debt", "balance transfer"],
        "calc": fc.calculate_credit_card_trap,
        "fixed_sources": [
            {"title": "Federal Reserve G.19 Consumer Credit (credit card interest rates)", "url": "https://www.federalreserve.gov/releases/g19/current/default.htm", "publisher": "Federal Reserve"},
        ],
        "variants": [
            dict(balance=5000, apr=0.24, pay_low=150, pay_high=250),
            dict(balance=3000, apr=0.22, pay_low=90, pay_high=150),
            dict(balance=8000, apr=0.24, pay_low=220, pay_high=400),
            dict(balance=10000, apr=0.27, pay_low=300, pay_high=500),
            dict(balance=2000, apr=0.25, pay_low=60, pay_high=120),
        ],
        "title_template": "Same Credit Card, {saved} Difference 💳",
        "script_template": (
            "Two people owe the same {p_balance} on a credit card at {p_apr} interest. "
            "One pays {p_pay_low} a month. "
            "It takes {time_low} to clear, and costs {interest_low} in interest. "
            "The other pays {p_pay_high} a month. "
            "They are debt-free in {time_high}, and pay only {interest_high} in interest. "
            "Same card, same balance, and a {saved} difference. "
            "Credit card interest compounds against you, so every extra dollar you pay "
            "goes straight to the balance and saves you money. "
            "Pay more than the minimum, and pay the highest rate first. "
            "How fast are you paying off your cards? Tell us below!"
        ),
        "summary": "Paying a little more each month on a credit card saves a lot. Here is the exact payoff math.",
    },
    {
        "id": "car_loan_term",
        "keywords": ["car loan", "auto loan", "car payment", "vehicle", "car prices", "auto debt"],
        "calc": fc.calculate_car_loan_term,
        "variants": [
            dict(principal=40000, apr=0.08, short_months=48, long_months=72),
            dict(principal=30000, apr=0.07, short_months=36, long_months=72),
            dict(principal=50000, apr=0.09, short_months=60, long_months=84),
            dict(principal=25000, apr=0.10, short_months=48, long_months=72),
        ],
        "title_template": "The Long Car Loan Trap: {hook_number} Extra 🚗",
        "script_template": (
            "That lower car payment could cost you {hook_number} more. "
            "Here is the math dealers hope you skip. "
            "Borrow {p_principal} for a car at {p_apr} interest. "
            "Over {p_short_months} months, your payment is {pmt_short}, and you pay {interest_short} in interest. "
            "Stretch it to {p_long_months} months, and the payment drops to {pmt_long}. "
            "Feels cheaper, right? "
            "But now you pay {interest_long} in interest, {hook_number} more for the exact same car. "
            "And longer loans make it easier to owe more than the car is worth. "
            "Pick the shortest loan you can comfortably afford. "
            "What is your car payment? Tell us in the comments!"
        ),
        "summary": "A longer car loan lowers the payment but raises the cost. Here is the exact interest math.",
    },
    {
        "id": "latte_factor",
        "keywords": ["coffee", "daily spending", "small purchases", "budget", "subscriptions", "frugal"],
        "calc": fc.calculate_latte_factor,
        "variants": [
            dict(daily=6, annual_return=0.08, years=30),
            dict(daily=10, annual_return=0.08, years=30),
            dict(daily=5, annual_return=0.08, years=40),
            dict(daily=15, annual_return=0.08, years=25),
        ],
        "title_template": "Your {p_daily} Daily Habit = {hook_number} ☕",
        "script_template": (
            "A {p_daily} daily habit could be worth {hook_number}. "
            "Here is the math. "
            "{p_daily} a day is about {monthly} a month. "
            "Over {p_years} years, that adds up to {spent} spent. "
            "But if you invested that same money every month at {p_annual_return} a year, "
            "it would grow to {fv}. "
            "That is the hidden price of small daily spending. "
            "You do not have to quit everything you enjoy. "
            "Just know the real trade-off, and invest whatever you can cut. "
            "What daily expense would you cut first? Tell us in the comments!"
        ),
        "summary": "Small daily spending adds up. Here is what a daily habit would grow to if invested instead.",
    },
    {
        "id": "employer_match",
        "keywords": ["401(k) match", "employer match", "401k", "retirement plan", "workplace retirement"],
        "calc": fc.calculate_employer_match,
        "variants": [
            dict(salary=60000, match_rate=0.5, match_cap=0.06, annual_return=0.07, years=30),
            dict(salary=50000, match_rate=1.0, match_cap=0.05, annual_return=0.07, years=30),
            dict(salary=80000, match_rate=0.5, match_cap=0.06, annual_return=0.07, years=35),
            dict(salary=100000, match_rate=1.0, match_cap=0.03, annual_return=0.07, years=25),
        ],
        "title_template": "Skipping Your 401(k) Match Costs {hook_number} 🎁",
        "script_template": (
            "Skipping your 401(k) match could cost you {hook_number}. "
            "Here is the free money most people leave behind. "
            "Say you earn {p_salary}, and your employer matches {p_match_rate} of what you put in, "
            "up to {p_match_cap} of your pay. "
            "Contribute enough to get it, and that is {yearly_match} of free money every year. "
            "Over {p_years} years, the match alone adds up to {match_total}. "
            "Invested at {p_annual_return} a year, it grows to {fv}. "
            "Skip it, and that money is gone forever. "
            "Check your plan today and contribute at least enough to get the full match. "
            "Does your job offer a match? Tell us below!"
        ),
        "summary": "An employer 401(k) match is free money. Here is exactly what it grows to over a career.",
    },
    {
        "id": "student_loan_extra",
        "keywords": ["student loan", "student debt", "college debt", "loan forgiveness", "repayment"],
        "calc": fc.calculate_student_loan_extra,
        "fixed_sources": [
            {"title": "Federal Student Aid: Interest Rates", "url": "https://studentaid.gov/understand-aid/types/loans/interest-rates", "publisher": "U.S. Department of Education"},
        ],
        "variants": [
            dict(balance=30000, apr=0.065, years=10, extra=100),
            dict(balance=40000, apr=0.07, years=10, extra=200),
            dict(balance=20000, apr=0.055, years=10, extra=50),
            dict(balance=60000, apr=0.075, years=10, extra=300),
        ],
        "title_template": "{p_extra} Extra On Student Loans Saves {hook_number} 🎓",
        "script_template": (
            "Paying just {p_extra} extra a month on your student loans could save you {hook_number}. "
            "Here is the math. "
            "Say you owe {p_balance} at {p_apr} interest on a standard ten-year plan. "
            "Your payment is {pmt} a month, and you pay {interest_std} in interest. "
            "Now add {p_extra} a month. "
            "You are debt-free in {time_extra}, {months_saved} months early, "
            "and you pay only {interest_extra} in interest. "
            "That is {saved} back in your pocket. "
            "Every extra dollar goes straight to the balance, so the interest shrinks faster. "
            "How much do you owe in student loans? Tell us in the comments!"
        ),
        "summary": "A small extra payment on a student loan cuts years and interest. Here is the exact math.",
    },
    {
        "id": "mortgage_extra_payment",
        "keywords": ["extra payment", "pay off mortgage", "mortgage payoff", "principal payment", "home equity"],
        "calc": fc.calculate_mortgage_extra_payment,
        "variants": [
            dict(loan=400000, apr=0.07, years=30, extra=200),
            dict(loan=300000, apr=0.065, years=30, extra=100),
            dict(loan=500000, apr=0.07, years=30, extra=500),
            dict(loan=250000, apr=0.06, years=30, extra=150),
        ],
        "title_template": "{p_extra} Extra On Your Mortgage Saves {hook_number} 🏡",
        "script_template": (
            "Adding just {p_extra} a month to your mortgage could save you {hook_number}. "
            "Here is the math. "
            "On a {p_loan} mortgage at {p_apr} for thirty years, your payment is {pmt} a month. "
            "Over the full loan, you pay {interest_std} in interest. "
            "Now add {p_extra} extra every month, straight to the principal. "
            "You pay the house off in {time_extra} instead of thirty years, "
            "and you save {saved} in interest. "
            "Check that your lender applies extra payments to principal, "
            "and keep an emergency fund first. "
            "Would you pay off your house early, or invest instead? Tell us below!"
        ),
        "summary": "A small extra mortgage payment saves a lot of interest. Here is the exact payoff math.",
    },
    {
        "id": "rule_of_72",
        "keywords": ["double your money", "rule of 72", "long-term investing", "compounding", "buy and hold"],
        "calc": fc.calculate_rule_of_72,
        "variants": [
            dict(principal=10000, annual_return=0.08, start_age=25, doublings=4),
            dict(principal=5000, annual_return=0.09, start_age=22, doublings=5),
            dict(principal=20000, annual_return=0.06, start_age=30, doublings=3),
            dict(principal=1000, annual_return=0.10, start_age=18, doublings=6),
        ],
        "extra": lambda p, c: {"age_last": c[f"age_{p['doublings']}"], "val_last": c[f"val_{p['doublings']}"]},
        "title_template": "The Rule of 72: {p_principal} Becomes {hook_number} 📈",
        "script_template": (
            "Here is a one-second trick to see how fast your money doubles. "
            "It is called the rule of 72. "
            "Divide 72 by your yearly return. "
            "At {p_annual_return}, 72 divided by that is about {step}, "
            "so your money doubles roughly every {step} years. "
            "Invest {p_principal} at age {p_start_age} and never touch it. "
            "By {age_1}, it is about {val_1}. "
            "Keep waiting, and by {age_last} it reaches {val_last}. "
            "The last doubling adds more than all the earlier ones combined. "
            "That is why starting early matters so much. "
            "How old were you when you started investing? Tell us below!"
        ),
        "summary": "The rule of 72 shows how fast money doubles. Here is the exact compounding behind it.",
    },
    {
        "id": "hysa_vs_checking",
        "keywords": ["savings account", "high-yield", "hysa", "savings rate", "bank", "deposit rates", "cash"],
        "calc": fc.calculate_hysa_vs_checking,
        "fixed_sources": [
            {"title": "FDIC National Rates and Rate Caps", "url": "https://www.fdic.gov/national-rates-and-rate-caps", "publisher": "FDIC"},
        ],
        "variants": [
            dict(amount=10000, hysa_rate=0.04, checking_rate=0.0001, years=5),
            dict(amount=25000, hysa_rate=0.04, checking_rate=0.0001, years=5),
            dict(amount=50000, hysa_rate=0.035, checking_rate=0.0001, years=4),
            dict(amount=5000, hysa_rate=0.035, checking_rate=0.0001, years=10),
        ],
        "title_template": "Your Bank Is Costing You {hook_number} 🏦",
        "script_template": (
            "If your savings sit in a regular checking account, you may be missing out on {hook_number}. "
            "Here is the math. "
            "Many checking accounts pay almost nothing, around {p_checking_rate} a year. "
            "Put {p_amount} there, and after {p_years} years you have about {lo}. "
            "Move the same money to a high-yield savings account paying {p_hysa_rate}, "
            "and it grows to {hi}. "
            "That is {diff} more, for doing almost nothing. "
            "Rates change, so compare a few banks and make sure they are FDIC insured. "
            "Where do you keep your emergency fund? Tell us in the comments!"
        ),
        "summary": "Where you keep your cash matters. Here is the exact interest difference between accounts.",
    },
    {
        "id": "millionaire_by_age",
        "keywords": ["millionaire", "retire", "retirement savings", "how much to save", "net worth"],
        "calc": fc.calculate_millionaire_by_age,
        "variants": [
            dict(annual_return=0.08, retire_age=65),
            dict(annual_return=0.07, retire_age=65),
            dict(annual_return=0.10, retire_age=65),
            dict(annual_return=0.08, retire_age=60),
        ],
        "title_template": "$1 Million By {p_retire_age}? Start With {hook_number} 🎯",
        "script_template": (
            "How much do you need to invest each month to become a millionaire by {p_retire_age}? "
            "It depends on when you start. "
            "Earning {p_annual_return} a year, start at {age_0}, and you need {need_0} a month. "
            "Wait until {age_1}, and it jumps to {need_1} a month. "
            "Start at {age_2}, and you need {need_2} every single month. "
            "Every ten years you wait, the monthly amount {growth_phrase}. "
            "The best time to start was yesterday. The second best time is today. "
            "How old are you, and when did you start investing? Tell us below!"
        ),
        "summary": "The monthly amount needed to reach $1 million depends on your starting age. Here is the exact math.",
    },
    {
        "id": "four_percent_rule",
        "keywords": ["4% rule", "retirement income", "early retirement", "fire", "withdrawal", "nest egg"],
        "calc": fc.calculate_four_percent_rule,
        "variants": [
            dict(spending=40000, annual_return=0.07, years=30),
            dict(spending=60000, annual_return=0.07, years=25),
            dict(spending=80000, annual_return=0.08, years=30),
            dict(spending=30000, annual_return=0.07, years=20),
        ],
        "title_template": "Your Retirement Number: {hook_number} 🏖️",
        "script_template": (
            "How much do you need to retire? There is a simple rule. "
            "It is called the 4% rule. "
            "Studies found that withdrawing about 4% a year has historically lasted around thirty years. "
            "So multiply your yearly spending by 25. "
            "Want to spend {p_spending} a year? Your number is {target}. "
            "Sounds huge, but here is how to get there. "
            "Invest {monthly} a month for {p_years} years at {p_annual_return}, and you reach it. "
            "It is a guideline, not a guarantee, so adjust as markets change. "
            "What is your retirement number? Tell us in the comments!"
        ),
        "summary": "The 4% rule turns yearly spending into a retirement target. Here is the exact math to reach it.",
    },
]
