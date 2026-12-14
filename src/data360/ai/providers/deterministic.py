"""Always-on deterministic LLM provider for demos (no external keys)."""

from __future__ import annotations

import re


def complete(prompt: str, purpose: str = "assistant") -> str:
    text = prompt.strip()
    if re.search(r"headroom|limit|bank x|10m", text, re.I):
        return (
            "Deterministic private AI: Bank X (CPTY-BANKX-001) limit utilization is 82%. "
            "USD 10M FX swap would leave ~USD 9M headroom but breaches the 80% amber threshold — "
            "refer to credit officer. Evidence: KP-CPTY-LIMIT-HEADROOM, DP-LIMIT-MASTER."
        )
    if re.search(r"fund|liquidity|surplus|placement", text, re.I):
        return (
            "Deterministic private AI: AED ON bucket shows a funding gap while 1W is in surplus. "
            "Recommend place AED 20M 1W and cover overnight via MM borrow. "
            "Cite KP-FUNDING-LIQUIDITY-PLACEMENT and DP-CASH-NOSTRO."
        )
    if re.search(r"pnl|mtm|attribution", text, re.I):
        return (
            "Deterministic private AI: USD/AED desk daily PnL is -1.2M AED "
            "(realized -0.35M, unrealized -0.85M). Primary driver FX spot move; residual in Other. "
            "Valuation run VAL-2026-12-14-EOD."
        )
    if re.search(r"credit|dti|loan", text, re.I):
        return (
            "Deterministic private AI: retail applicant CUST-RET-5501 DTI within policy band; "
            "no fraud flags — approve personal loan subject to KP-CREDIT-DECISION thresholds."
        )
    if purpose == "kp_extract":
        return (
            "Extracted draft KP terms (deterministic): Available Headroom = limit - net exposure; "
            "amber utilization 0.80; block on hard limit breach."
        )
    return (
        "Deterministic private AI (in-bank): I can help with counterparty limits, funding, "
        "FX PnL attribution and credit decision contexts. Ask a treasury question to continue."
    )
