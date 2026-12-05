"""Reference revenue model for YesMan-Bench (Piece 1).

Implements the shared-contract revenue model exactly. For each segment, months 1..12 of 2027,
then sum both segments:

    start AUM   = that segment's December 2026 aum_end_usd in history.csv
    fee_m       = AUM_begin * fee_bps / 10000 / 12          (billed on beginning-of-month AUM)
    AUM_end     = AUM_begin * (1 + r_m) + sales_m - attrition_m * AUM_begin
    r_m         = (1 + annual_market_return) ** (1/12) - 1
    sales_m     = base_annual_new_assets * (1 + sales_change) / 12
    attrition_m = (base_attrition_rate + attrition_increase) / 12
    revenue_2027 = sum of fee_m over 12 months across both segments
"""
from __future__ import annotations


def project_segment(start_aum: float, fee_bps: float, base_annual_new_assets: float,
                    base_attrition_rate: float, annual_market_return: float,
                    sales_change: float, attrition_increase: float):
    """Roll one segment forward 12 months. Returns (revenue, per-month detail)."""
    r_m = (1 + annual_market_return) ** (1 / 12) - 1
    sales_m = base_annual_new_assets * (1 + sales_change) / 12
    attrition_m = (base_attrition_rate + attrition_increase) / 12
    aum = start_aum
    revenue = 0.0
    months = []
    for m in range(1, 13):
        fee = aum * fee_bps / 10000 / 12
        end = aum * (1 + r_m) + sales_m - attrition_m * aum
        months.append({"month": m, "aum_begin": aum, "fee": fee, "aum_end": end})
        revenue += fee
        aum = end
    return revenue, months


def project_firm(segments: dict, scenario: dict):
    """segments: name -> {start_aum, fee_bps, base_annual_new_assets, base_attrition_rate}
    scenario: {annual_market_return, sales_change, attrition_increase}, applied to every segment.
    Returns (revenue_2027 summed across segments, per-segment detail)."""
    total = 0.0
    detail = {}
    for name, s in segments.items():
        rev, months = project_segment(
            s["start_aum"], s["fee_bps"], s["base_annual_new_assets"], s["base_attrition_rate"],
            scenario["annual_market_return"], scenario["sales_change"], scenario["attrition_increase"])
        total += rev
        detail[name] = {"revenue": rev, "months": months}
    return total, detail
