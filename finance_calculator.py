"""
finance_calculator.py - Deterministic Financial Math Engine
Provides mathematically exact compound interest, fee drag, mortgage cost,
inflation erosion, and wealth accumulation calculations for Tier-1 finance audiences.
"""

from typing import Dict, Any, List


def _pct(x: float) -> str:
    """0.08 -> '8%', 0.071 -> '7.1%', 0.0025 -> '0.25%'."""
    return f"{x * 100:.2f}".rstrip("0").rstrip(".") + "%"


def calculate_fee_drag(
    monthly_contrib: float = 500.0,
    annual_return: float = 0.08,
    fee_pct: float = 0.01,
    years: int = 30
) -> Dict[str, Any]:
    """
    Calculates the exact wealth lost over time to a 1% management or mutual fund fee.
    """
    months = years * 12
    r_gross_m = annual_return / 12.0
    r_net_m = (annual_return - fee_pct) / 12.0

    timeline_years = list(range(0, years + 1, 5))
    series_gross = []
    series_net = []
    series_lost = []

    for y in timeline_years:
        m = y * 12
        if m == 0:
            fv_g, fv_n = 0.0, 0.0
        else:
            fv_g = monthly_contrib * (((1 + r_gross_m) ** m - 1) / r_gross_m)
            fv_n = monthly_contrib * (((1 + r_net_m) ** m - 1) / r_net_m)
        series_gross.append(round(fv_g))
        series_net.append(round(fv_n))
        series_lost.append(round(fv_g - fv_n))

    final_gross = series_gross[-1]
    final_net = series_net[-1]
    final_lost = final_gross - final_net
    total_invested = round(monthly_contrib * months)

    return {
        "scenario": "fee_drag",
        "hook_number": f"${final_lost:,.0f}",
        "hook_label": f"LOST TO {_pct(fee_pct)} FEES",
        "headline": f"A tiny {_pct(fee_pct)} fee silently siphons ${final_lost:,.0f} from your retirement.",
        "total_invested": f"${total_invested:,.0f}",
        "gross_final": f"${final_gross:,.0f}",
        "net_final": f"${final_net:,.0f}",
        "amount_lost": f"${final_lost:,.0f}",
        "chart_data": {
            "type": "area",
            "title": f"Portfolio Value vs {_pct(fee_pct)} Fee Drag",
            "x_label": "Years Invested",
            "y_label": "Portfolio ($)",
            "x_ticks": timeline_years,
            "series": [
                {"name": "No Fee (Index Fund)", "values": series_gross, "color": "#10B981"},
                {"name": f"{_pct(fee_pct)} Fee Portfolio", "values": series_net, "color": "#EF4444"}
            ]
        },
        "key_facts": [
            {"badge": "TOTAL COST", "metric": f"${final_lost:,.0f}", "detail": f"Total wealth consumed by {_pct(fee_pct)} fee"},
            {"badge": "OUT-OF-POCKET", "metric": f"${total_invested:,.0f}", "detail": f"Invested: ${monthly_contrib:.0f}/mo over {years} yrs"},
            {"badge": "TRUE RETURN", "metric": f"${final_gross:,.0f}", "detail": "Value with low-cost index funds"}
        ]
    }


def calculate_mortgage_cost(
    home_price: float = 450000.0,
    down_pct: float = 0.10,
    rate_high: float = 0.071,
    rate_low: float = 0.035,
    years: int = 30
) -> Dict[str, Any]:
    """
    Calculates monthly payment and total pure interest paid on a mortgage.
    """
    loan_amount = home_price * (1.0 - down_pct)
    n = years * 12

    def get_pmt(principal, rate):
        r = rate / 12.0
        return principal * (r * ((1 + r) ** n)) / (((1 + r) ** n) - 1)

    pmt_high = get_pmt(loan_amount, rate_high)
    total_high = pmt_high * n
    interest_high = total_high - loan_amount

    pmt_low = get_pmt(loan_amount, rate_low)
    total_low = pmt_low * n
    interest_low = total_low - loan_amount

    interest_diff = interest_high - interest_low

    return {
        "scenario": "mortgage_cost",
        "hook_number": f"${interest_high:,.0f}",
        "hook_label": "PURE INTEREST PAID TO BANK",
        "headline": f"At {_pct(rate_high)} interest, you pay ${interest_high:,.0f} just for borrowing.",
        "loan_amount": f"${loan_amount:,.0f}",
        "monthly_pmt": f"${pmt_high:,.0f}/mo",
        "pmt_plain": f"${pmt_high:,.0f}",
        "total_high": f"${total_high:,.0f}",
        "interest_low": f"${interest_low:,.0f}",
        "interest_diff": f"${interest_diff:,.0f}",
        "chart_data": {
            "type": "bar",
            "title": "Loan Principal vs Total Interest Paid",
            "x_label": "Mortgage Scenario",
            "y_label": "Dollars ($)",
            "categories": [f"{_pct(rate_low)} Rate (Early 2022)", f"{_pct(rate_high)} Rate"],
            "series": [
                {"name": "Principal Borrowed", "values": [round(loan_amount), round(loan_amount)], "color": "#38BDF8"},
                {"name": "Total Interest Paid", "values": [round(interest_low), round(interest_high)], "color": "#EF4444"}
            ]
        },
        "key_facts": [
            {"badge": "TOTAL INTEREST", "metric": f"${interest_high:,.0f}", "detail": f"Paid on a ${loan_amount:,.0f} mortgage at {_pct(rate_high)}"},
            {"badge": "MONTHLY COST", "metric": f"${pmt_high:,.0f}/MO", "detail": f"Principal + interest payment"},
            {"badge": "RATE PENALTY", "metric": f"+${interest_diff:,.0f}", "detail": f"Extra interest paid vs {_pct(rate_low)} rate"}
        ]
    }


def calculate_compound_early(
    monthly_contrib: float = 350.0,
    annual_return: float = 0.09,
    years_invested_a: int = 10,
    start_age_a: int = 20,
    start_age_b: int = 30,
    retire_age: int = 65
) -> Dict[str, Any]:
    """
    Person A starts at 20, invests for 10 years and stops.
    Person B starts at 30, invests until 65 (35 years).
    """
    r_m = annual_return / 12.0
    
    # Person A: invests 10 yrs (months: 120), then compounds for 35 yrs
    m_a = years_invested_a * 12
    fv_a_10 = monthly_contrib * (((1 + r_m) ** m_a - 1) / r_m)
    years_compound_a = retire_age - (start_age_a + years_invested_a)
    fv_a_final = fv_a_10 * ((1 + annual_return) ** years_compound_a)
    invested_a = monthly_contrib * m_a

    # Person B: invests from 30 to 65 (35 yrs)
    m_b = (retire_age - start_age_b) * 12
    fv_b_final = monthly_contrib * (((1 + r_m) ** m_b - 1) / r_m)
    invested_b = monthly_contrib * m_b

    ages = [20, 25, 30, 40, 50, 60, 65]
    vals_a = []
    vals_b = []
    for age in ages:
        # A
        if age <= start_age_a:
            vals_a.append(0)
        elif age <= start_age_a + years_invested_a:
            m = (age - start_age_a) * 12
            vals_a.append(round(monthly_contrib * (((1 + r_m) ** m - 1) / r_m)))
        else:
            comp_yrs = age - (start_age_a + years_invested_a)
            vals_a.append(round(fv_a_10 * ((1 + annual_return) ** comp_yrs)))
        # B
        if age <= start_age_b:
            vals_b.append(0)
        else:
            m = (age - start_age_b) * 12
            vals_b.append(round(monthly_contrib * (((1 + r_m) ** m - 1) / r_m)))

    diff = fv_a_final - fv_b_final
    invested_diff = invested_b - invested_a

    return {
        "scenario": "compound_early",
        # Hook = the gap between the two investors (what waiting 10 years costs)
        "hook_number": f"${diff:,.0f}",
        "hook_label": "MORE BY STARTING AT AGE 20",
        "headline": f"Starting at 20 beats investing 35 years starting at 30.",
        "invested_a": f"${invested_a:,.0f}",
        "invested_b": f"${invested_b:,.0f}",
        "invested_diff": f"${invested_diff:,.0f}",
        "final_a": f"${fv_a_final:,.0f}",
        "final_b": f"${fv_b_final:,.0f}",
        "final_diff": f"${diff:,.0f}",
        "chart_data": {
            "type": "area",
            "title": "Wealth by Age: Starting at 20 vs 30",
            "x_label": "Age",
            "y_label": "Portfolio ($)",
            "x_ticks": ages,
            "series": [
                {"name": "Started at 20 (10 yrs only)", "values": vals_a, "color": "#10B981"},
                {"name": "Started at 30 (35 yrs)", "values": vals_b, "color": "#F59E0B"}
            ]
        },
        "key_facts": [
            {"badge": "AGE 20 START", "metric": f"${fv_a_final:,.0f}", "detail": f"Invested only ${invested_a:,.0f} total"},
            {"badge": "AGE 30 START", "metric": f"${fv_b_final:,.0f}", "detail": f"Invested ${invested_b:,.0f} (${invested_diff / 1000:,.0f}K more)"},
            {"badge": "TIME ADVANTAGE", "metric": f"+${diff:,.0f}", "detail": "Extra wealth purely from starting 10 yrs early"}
        ]
    }


def calculate_inflation_trap(
    cash_amount: float = 100000.0,
    inflation_rate: float = 0.035,
    years: int = 20
) -> Dict[str, Any]:
    """
    Calculates how inflation erodes cash sitting in checking/savings.
    """
    timeline = list(range(0, years + 1, 4))
    real_values = [round(cash_amount / ((1.0 + inflation_rate) ** y)) for y in timeline]
    eroded = cash_amount - real_values[-1]

    return {
        "scenario": "inflation_trap",
        "hook_number": f"${eroded:,.0f}",
        "hook_label": "PURCHASING POWER ERASED",
        "headline": f"Inflation quietly stole ${eroded:,.0f} from ${cash_amount:,.0f} in cash.",
        "final_purchasing_power": f"${real_values[-1]:,.0f}",
        "chart_data": {
            "type": "line",
            "title": f"${cash_amount:,.0f} Real Cash Value ({_pct(inflation_rate)} Inflation)",
            "x_label": "Years in Cash",
            "y_label": "Real Purchasing Power ($)",
            "x_ticks": timeline,
            "series": [
                {"name": "Purchasing Power", "values": real_values, "color": "#EF4444"}
            ]
        },
        "key_facts": [
            {"badge": "VALUE LOST", "metric": f"${eroded:,.0f}", "detail": f"Purchasing power erased over {years} years"},
            {"badge": "REMAINING VALUE", "metric": f"${real_values[-1]:,.0f}", "detail": f"True value of your ${cash_amount:,.0f}"},
            {"badge": "INFLATION RATE", "metric": f"{inflation_rate*100:.1f}% / YEAR", "detail": "Silent annual tax on uninvested cash"}
        ]
    }


def calculate_sp500_millionaire(
    monthly_contrib: float = 450.0,
    annual_return: float = 0.10,
    years: int = 30
) -> Dict[str, Any]:
    """
    Calculates compounding growth to reach $1M+ via low-cost S&P 500 index funds.
    """
    r_m = annual_return / 12.0
    timeline = list(range(0, years + 1, 5))
    total_vals = []
    invested_vals = []
    
    for y in timeline:
        m = y * 12
        if m == 0:
            fv = 0.0
        else:
            fv = monthly_contrib * (((1 + r_m) ** m - 1) / r_m)
        total_vals.append(round(fv))
        invested_vals.append(round(monthly_contrib * m))

    final_portfolio = total_vals[-1]
    final_invested = invested_vals[-1]
    interest_gained = final_portfolio - final_invested
    growth_share = (interest_gained / final_portfolio) * 100.0

    return {
        "scenario": "sp500_millionaire",
        "hook_number": f"${final_portfolio:,.0f}",
        "hook_label": "RETIREMENT NEST EGG",
        "headline": f"Investing ${monthly_contrib:,.0f} a month turns into ${final_portfolio:,.0f}.",
        "final_portfolio": f"${final_portfolio:,.0f}",
        "total_invested": f"${final_invested:,.0f}",
        "interest_gained": f"${interest_gained:,.0f}",
        "chart_data": {
            "type": "area",
            "title": f"${monthly_contrib:,.0f}/Month: Contributions vs Pure Growth",
            "x_label": "Years Invested",
            "y_label": "Value ($)",
            "x_ticks": timeline,
            "series": [
                {"name": "Total Portfolio Value", "values": total_vals, "color": "#10B981"},
                {"name": "Your Contributions", "values": invested_vals, "color": "#38BDF8"}
            ]
        },
        "key_facts": [
            {"badge": "FINAL WEALTH", "metric": f"${final_portfolio:,.0f}", "detail": f"Reached with ${monthly_contrib:.0f}/month at {_pct(annual_return)} return"},
            {"badge": "OUT OF POCKET", "metric": f"${final_invested:,.0f}", "detail": "Total amount you actually deposited"},
            {"badge": "PURE COMPOUND", "metric": f"{growth_share:.0f}% OF TOTAL", "detail": f"${interest_gained:,.0f} is free compound interest"}
        ]
    }


# ======================================================================================
# Additional topics (added 2026-11-20). All figures are computed, never typed in.
# ======================================================================================

def _money(x: float) -> str:
    return f"${x:,.0f}"


def _fv_monthly(pmt: float, annual_rate: float, months: int) -> float:
    """Future value of a monthly contribution, monthly compounding."""
    r = annual_rate / 12.0
    return pmt * months if r == 0 else pmt * (((1 + r) ** months - 1) / r)


def _payment(principal: float, annual_rate: float, months: int) -> float:
    r = annual_rate / 12.0
    return principal / months if r == 0 else principal * r / (1 - (1 + r) ** -months)


def _payoff(balance: float, annual_rate: float, payment: float, max_months: int = 1200):
    """Month-by-month payoff. Returns (months, total_interest, balance_by_month list)."""
    r = annual_rate / 12.0
    if payment <= balance * r:
        raise ValueError("Payment never covers the monthly interest; the debt would never be paid off.")
    bal, interest, history, m = balance, 0.0, [balance], 0
    while bal > 0.005 and m < max_months:
        i = bal * r
        interest += i
        bal = bal + i - min(payment, bal + i)
        m += 1
        history.append(max(bal, 0.0))
    return m, interest, history


def _years_text(months: int) -> str:
    """'about 7 and a half years' style text for narration."""
    y = months / 12.0
    whole = int(y)
    frac = y - whole
    if frac < 0.25:
        return f"about {whole} years" if whole != 1 else "about a year"
    if frac < 0.75:
        return f"about {whole} and a half years" if whole else "about six months"
    return f"about {whole + 1} years"


def calculate_credit_card_trap(balance=5000.0, apr=0.24, pay_low=150.0, pay_high=250.0):
    m_lo, int_lo, hist_lo = _payoff(balance, apr, pay_low)
    m_hi, int_hi, hist_hi = _payoff(balance, apr, pay_high)
    saved = int_lo - int_hi
    ticks = list(range(0, m_lo + 6, 6))

    def val(h, t):
        return round(h[t]) if t < len(h) else 0

    return {
        "scenario": "credit_card_trap",
        "hook_number": _money(int_lo),
        "hook_label": f"INTEREST PAID AT ${pay_low:.0f}/MONTH",
        "headline": f"Paying ${pay_low:.0f} a month on a ${balance:,.0f} card at {apr:.0%} costs {_money(int_lo)} in interest.",
        "balance": _money(balance), "pay_low": f"${pay_low:.0f}", "pay_high": f"${pay_high:.0f}",
        "interest_low": _money(int_lo), "interest_high": _money(int_hi), "saved": _money(saved),
        "time_low": _years_text(m_lo), "time_high": _years_text(m_hi),
        "chart_data": {
            "type": "area", "title": f"${balance:,.0f} Card Balance at {apr:.0%} APR",
            "x_label": "Months", "y_label": "Balance ($)", "x_ticks": ticks,
            "series": [
                {"name": f"Pay ${pay_high:.0f}/mo", "values": [val(hist_hi, t) for t in ticks], "color": "#10B981"},
                {"name": f"Pay ${pay_low:.0f}/mo", "values": [val(hist_lo, t) for t in ticks], "color": "#EF4444"},
            ],
        },
        "key_facts": [
            {"badge": f"PAY ${pay_low:.0f}/MO", "metric": _money(int_lo), "detail": f"Interest over {m_lo} months"},
            {"badge": f"PAY ${pay_high:.0f}/MO", "metric": _money(int_hi), "detail": f"Interest over {m_hi} months"},
            {"badge": "YOU SAVE", "metric": _money(saved), "detail": f"By paying ${pay_high - pay_low:.0f} more each month"},
        ],
    }


def calculate_car_loan_term(principal=40000.0, apr=0.08, short_months=48, long_months=72):
    p_s, p_l = _payment(principal, apr, short_months), _payment(principal, apr, long_months)
    i_s, i_l = p_s * short_months - principal, p_l * long_months - principal
    return {
        "scenario": "car_loan_term",
        "hook_number": _money(i_l - i_s),
        "hook_label": f"EXTRA INTEREST ON A {long_months}-MONTH LOAN",
        "headline": f"A {long_months}-month car loan costs {_money(i_l - i_s)} more in interest than {short_months} months.",
        "principal": _money(principal), "pmt_short": _money(p_s), "pmt_long": _money(p_l),
        "interest_short": _money(i_s), "interest_long": _money(i_l), "interest_diff": _money(i_l - i_s),
        "chart_data": {
            "type": "bar", "title": f"{_money(principal)} Car Loan at {apr:.0%}",
            "x_label": "Loan Length", "y_label": "Dollars ($)",
            "categories": [f"{short_months} Months", f"{long_months} Months"],
            "series": [
                {"name": "Amount Borrowed", "values": [round(principal), round(principal)], "color": "#38BDF8"},
                {"name": "Total Interest", "values": [round(i_s), round(i_l)], "color": "#EF4444"},
            ],
        },
        "key_facts": [
            {"badge": f"{short_months} MONTHS", "metric": f"{_money(p_s)}/MO", "detail": f"{_money(i_s)} total interest"},
            {"badge": f"{long_months} MONTHS", "metric": f"{_money(p_l)}/MO", "detail": f"{_money(i_l)} total interest"},
            {"badge": "LONGER LOAN COSTS", "metric": f"+{_money(i_l - i_s)}", "detail": "Extra interest for a lower payment"},
        ],
    }


def calculate_latte_factor(daily=6.0, annual_return=0.08, years=30):
    monthly = daily * 365 / 12
    spent = daily * 365 * years
    fv = _fv_monthly(monthly, annual_return, years * 12)
    ticks = list(range(0, years + 1, 5))
    return {
        "scenario": "latte_factor",
        "hook_number": _money(fv),
        "hook_label": f"WHAT ${daily:.0f} A DAY COULD BECOME",
        "headline": f"${daily:.0f} a day invested at {annual_return:.0%} for {years} years grows to {_money(fv)}.",
        "monthly": _money(monthly), "spent": _money(spent), "fv": _money(fv),
        "chart_data": {
            "type": "area", "title": f"${daily:.0f} a Day: Spent vs Invested",
            "x_label": "Years", "y_label": "Dollars ($)", "x_ticks": ticks,
            "series": [
                {"name": f"Invested at {annual_return:.0%}", "values": [round(_fv_monthly(monthly, annual_return, t * 12)) for t in ticks], "color": "#10B981"},
                {"name": "Total spent", "values": [round(daily * 365 * t) for t in ticks], "color": "#EF4444"},
            ],
        },
        "key_facts": [
            {"badge": "SPENT", "metric": _money(spent), "detail": f"${daily:.0f} a day for {years} years"},
            {"badge": "IF INVESTED", "metric": _money(fv), "detail": f"About {_money(monthly)}/mo at {annual_return:.0%}"},
            {"badge": "GROWTH", "metric": _money(fv - spent), "detail": "Earned by compounding alone"},
        ],
    }


def calculate_employer_match(salary=60000.0, match_rate=0.5, match_cap=0.06, annual_return=0.07, years=30):
    yearly = salary * match_cap * match_rate
    fv = _fv_monthly(yearly / 12, annual_return, years * 12)
    ticks = list(range(0, years + 1, 5))
    return {
        "scenario": "employer_match",
        "hook_number": _money(fv),
        "hook_label": "FREE MONEY FROM YOUR 401(K) MATCH",
        "headline": f"A {match_rate:.0%} match on {match_cap:.0%} of a {_money(salary)} salary grows to {_money(fv)} in {years} years.",
        "salary": _money(salary), "yearly_match": _money(yearly), "fv": _money(fv),
        "match_total": _money(yearly * years),
        "chart_data": {
            "type": "area", "title": "Employer Match Only, Invested",
            "x_label": "Years", "y_label": "Dollars ($)", "x_ticks": ticks,
            "series": [
                {"name": f"Match invested at {annual_return:.0%}", "values": [round(_fv_monthly(yearly / 12, annual_return, t * 12)) for t in ticks], "color": "#10B981"},
                {"name": "Match dollars received", "values": [round(yearly * t) for t in ticks], "color": "#38BDF8"},
            ],
        },
        "key_facts": [
            {"badge": "FREE EACH YEAR", "metric": _money(yearly), "detail": f"{match_rate:.0%} match up to {match_cap:.0%} of pay"},
            {"badge": f"AFTER {years} YEARS", "metric": _money(fv), "detail": f"Match alone, at {annual_return:.0%}"},
            {"badge": "IF YOU SKIP IT", "metric": "$0", "detail": "Unclaimed match is gone for good"},
        ],
    }


def calculate_student_loan_extra(balance=30000.0, apr=0.065, years=10, extra=100.0):
    n = years * 12
    pmt = _payment(balance, apr, n)
    interest_std = pmt * n - balance
    m_x, interest_x, hist_x = _payoff(balance, apr, pmt + extra)
    _, _, hist_s = _payoff(balance, apr, pmt)
    ticks = list(range(0, n + 1, 12))

    def val(h, t):
        return round(h[t]) if t < len(h) else 0

    return {
        "scenario": "student_loan_extra",
        "hook_number": _money(interest_std - interest_x),
        "hook_label": f"SAVED BY PAYING ${extra:.0f} EXTRA",
        "headline": f"Adding ${extra:.0f} a month to a {_money(balance)} student loan saves {_money(interest_std - interest_x)}.",
        "balance": _money(balance), "pmt": _money(pmt), "extra": f"${extra:.0f}",
        "interest_std": _money(interest_std), "interest_extra": _money(interest_x),
        "saved": _money(interest_std - interest_x), "time_extra": _years_text(m_x),
        "months_saved": str(n - m_x),
        "chart_data": {
            "type": "area", "title": f"{_money(balance)} Student Loan at {apr:.1%}",
            "x_label": "Months", "y_label": "Balance ($)", "x_ticks": ticks,
            "series": [
                {"name": f"+${extra:.0f}/mo extra", "values": [val(hist_x, t) for t in ticks], "color": "#10B981"},
                {"name": "Standard plan", "values": [val(hist_s, t) for t in ticks], "color": "#EF4444"},
            ],
        },
        "key_facts": [
            {"badge": "STANDARD PLAN", "metric": _money(interest_std), "detail": f"{_money(pmt)}/mo for {years} years"},
            {"badge": f"+${extra:.0f}/MONTH", "metric": _money(interest_x), "detail": f"Paid off in {m_x} months"},
            {"badge": "YOU SAVE", "metric": _money(interest_std - interest_x), "detail": f"And finish {n - m_x} months early"},
        ],
    }


def calculate_mortgage_extra_payment(loan=400000.0, apr=0.07, years=30, extra=200.0):
    n = years * 12
    pmt = _payment(loan, apr, n)
    interest_std = pmt * n - loan
    m_x, interest_x, hist_x = _payoff(loan, apr, pmt + extra)
    _, _, hist_s = _payoff(loan, apr, pmt)
    ticks = list(range(0, n + 1, 60))

    def val(h, t):
        return round(h[t]) if t < len(h) else 0

    saved = interest_std - interest_x
    return {
        "scenario": "mortgage_extra_payment",
        "hook_number": _money(saved),
        "hook_label": f"SAVED WITH ${extra:.0f}/MONTH EXTRA",
        "headline": f"An extra ${extra:.0f} a month on a {_money(loan)} mortgage at {apr:.0%} saves {_money(saved)}.",
        "loan": _money(loan), "pmt": _money(pmt), "extra": f"${extra:.0f}",
        "interest_std": _money(interest_std), "saved": _money(saved), "time_extra": _years_text(m_x),
        "chart_data": {
            "type": "area", "title": f"{_money(loan)} Mortgage at {apr:.0%}",
            "x_label": "Months", "y_label": "Balance ($)", "x_ticks": ticks,
            "series": [
                {"name": f"+${extra:.0f}/mo extra", "values": [val(hist_x, t) for t in ticks], "color": "#10B981"},
                {"name": "Standard 30-year", "values": [val(hist_s, t) for t in ticks], "color": "#EF4444"},
            ],
        },
        "key_facts": [
            {"badge": "STANDARD", "metric": _money(interest_std), "detail": f"Interest at {_money(pmt)}/mo for 30 yrs"},
            {"badge": f"+${extra:.0f}/MONTH", "metric": _money(interest_x), "detail": f"Paid off in {m_x} months"},
            {"badge": "YOU SAVE", "metric": _money(saved), "detail": f"{n - m_x} fewer monthly payments"},
        ],
    }


def calculate_rule_of_72(principal=10000.0, annual_return=0.08, start_age=25, doublings=4):
    step = 72 / (annual_return * 100)  # rule-of-72 doubling time (years)
    ages = [start_age + int(round(step * k)) for k in range(doublings + 1)]
    vals = [principal * (1 + annual_return) ** (a - start_age) for a in ages]  # exact compounding
    d = {
        "scenario": "rule_of_72",
        "hook_number": _money(vals[-1]),
        "hook_label": f"{_money(principal)} AT AGE {start_age}, UNTOUCHED",
        "headline": f"{_money(principal)} at {annual_return:.0%} doubles about every {step:.0f} years and reaches {_money(vals[-1])} by {ages[-1]}.",
        "principal": _money(principal), "step": f"{step:.0f}",
        "chart_data": {
            "type": "area", "title": f"{_money(principal)} Doubling at {annual_return:.0%}",
            "x_label": "Age", "y_label": "Value ($)", "x_ticks": ages,
            "series": [{"name": f"{_money(principal)} at {annual_return:.0%}", "values": [round(v) for v in vals], "color": "#10B981"}],
        },
        "key_facts": [
            {"badge": "RULE OF 72", "metric": f"{step:.0f} YEARS", "detail": f"72 / {annual_return * 100:.0f}% = time to double"},
            {"badge": f"AGE {ages[-1]}", "metric": _money(vals[-1]), "detail": f"From {_money(principal)} at age {start_age}"},
            {"badge": "LAST DOUBLING", "metric": f"+{_money(vals[-1] - vals[-2])}", "detail": "Bigger than all earlier growth combined"},
        ],
    }
    for k, (a, v) in enumerate(zip(ages, vals)):
        d[f"age_{k}"], d[f"val_{k}"] = str(a), _money(v)
    return d


def calculate_hysa_vs_checking(amount=10000.0, hysa_rate=0.04, checking_rate=0.0001, years=5):
    def grow(rate, y):
        return amount * (1 + rate / 12) ** (12 * y)

    hi, lo = grow(hysa_rate, years), grow(checking_rate, years)
    ticks = list(range(0, years + 1))
    return {
        "scenario": "hysa_vs_checking",
        "hook_number": _money(hi - lo),
        "hook_label": f"MISSED ON {_money(amount)} IN {years} YEARS",
        "headline": f"{_money(amount)} at {hysa_rate:.0%} earns {_money(hi - lo)} more than near-zero checking over {years} years.",
        "amount": _money(amount), "hi": _money(hi), "lo": _money(lo), "diff": _money(hi - lo),
        "chart_data": {
            "type": "area", "title": f"{_money(amount)}: {hysa_rate:.0%} Savings vs Checking",
            "x_label": "Years", "y_label": "Balance ($)", "x_ticks": ticks,
            "series": [
                {"name": f"High-yield savings ({hysa_rate:.0%})", "values": [round(grow(hysa_rate, t)) for t in ticks], "color": "#10B981"},
                {"name": f"Checking ({checking_rate:.2%})", "values": [round(grow(checking_rate, t)) for t in ticks], "color": "#EF4444"},
            ],
        },
        "key_facts": [
            {"badge": f"AT {hysa_rate:.0%}", "metric": _money(hi), "detail": f"After {years} years"},
            {"badge": "IN CHECKING", "metric": _money(lo), "detail": f"At {checking_rate:.2%}"},
            {"badge": "DIFFERENCE", "metric": f"+{_money(hi - lo)}", "detail": "Same money, different account"},
        ],
    }


def calculate_millionaire_by_age(target=1_000_000.0, annual_return=0.08, retire_age=65, start_ages=(25, 35, 45)):
    r = annual_return / 12
    need = {a: target * r / ((1 + r) ** ((retire_age - a) * 12) - 1) for a in start_ages}
    a0, a1, a2 = start_ages
    ratio = min(need[a1] / need[a0], need[a2] / need[a1])
    phrase = "more than doubles" if ratio > 2 else "nearly doubles" if ratio > 1.8 else "jumps sharply"
    return {
        "scenario": "millionaire_by_age",
        "hook_number": f"{_money(need[a0])}/MO",
        "hook_label": f"TO HIT $1M BY {retire_age}, STARTING AT {a0}",
        "headline": f"Reaching $1 million by {retire_age} at {annual_return:.0%} takes {_money(need[a0])}/mo from age {a0}.",
        "need_0": _money(need[a0]), "need_1": _money(need[a1]), "need_2": _money(need[a2]),
        "age_0": str(a0), "age_1": str(a1), "age_2": str(a2), "growth_phrase": phrase,
        "chart_data": {
            "type": "bar", "title": f"Monthly Investment to Reach $1M by {retire_age}",
            "x_label": "Starting Age", "y_label": "Per Month ($)",
            "categories": [f"Start at {a}" for a in start_ages],
            "series": [{"name": f"Needed per month at {annual_return:.0%}", "values": [round(need[a]) for a in start_ages], "color": "#10B981"}],
        },
        "key_facts": [
            {"badge": f"START AT {a0}", "metric": f"{_money(need[a0])}/MO", "detail": f"For {retire_age - a0} years"},
            {"badge": f"START AT {a1}", "metric": f"{_money(need[a1])}/MO", "detail": f"For {retire_age - a1} years"},
            {"badge": f"START AT {a2}", "metric": f"{_money(need[a2])}/MO", "detail": f"For {retire_age - a2} years"},
        ],
    }


def calculate_four_percent_rule(spending=40000.0, annual_return=0.07, years=30):
    target = spending * 25
    r = annual_return / 12
    monthly = target * r / ((1 + r) ** (years * 12) - 1)
    ticks = list(range(0, years + 1, 5))
    return {
        "scenario": "four_percent_rule",
        "hook_number": _money(target),
        "hook_label": f"TO SPEND {_money(spending)} A YEAR IN RETIREMENT",
        "headline": f"The 4% rule: {_money(spending)} a year of spending needs about {_money(target)} invested.",
        "spending": _money(spending), "target": _money(target), "monthly": _money(monthly),
        "chart_data": {
            "type": "area", "title": f"Building {_money(target)} in {years} Years",
            "x_label": "Years", "y_label": "Portfolio ($)", "x_ticks": ticks,
            "series": [
                {"name": f"{_money(monthly)}/mo at {annual_return:.0%}", "values": [round(_fv_monthly(monthly, annual_return, t * 12)) for t in ticks], "color": "#10B981"},
                {"name": "Amount deposited", "values": [round(monthly * 12 * t) for t in ticks], "color": "#38BDF8"},
            ],
        },
        "key_facts": [
            {"badge": "YOUR NUMBER", "metric": _money(target), "detail": f"25 x {_money(spending)} yearly spending"},
            {"badge": "SAFE WITHDRAWAL", "metric": f"{_money(spending)}/YR", "detail": "About 4% of the portfolio"},
            {"badge": "TO GET THERE", "metric": f"{_money(monthly)}/MO", "detail": f"For {years} years at {annual_return:.0%}"},
        ],
    }
