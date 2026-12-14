"""Factual claim verification engine against the SpiceCoast Journeys Brand Brief."""

from __future__ import annotations

import re
from typing import Any


STYLE_CLICHES = [
    "hidden gem",
    "bucket list",
    "paradise on earth",
    "once in a lifetime",
]

UNVERIFIABLE_PATTERNS = [
    (
        re.compile(r"\b(?:named|ranked|voted)\b[^.]{0,60}\b(?:top|best|#1|number one)\b", re.IGNORECASE),
        "External ranking or award claim cannot be verified from the Brand Brief alone.",
        "External media / award registry (unprovided)",
    ),
    (
        re.compile(r"\b(?:municipal electric|newly launched)\s+\d{1,2}:\d{2}\b|\b4:40\s*p\.m\.", re.IGNORECASE),
        "Specific municipal ferry schedule cannot be verified from the Brand Brief alone.",
        "Kochi municipal ferry timetable (unprovided)",
    ),
    (
        re.compile(r"\bstate survey\b|\btravel weekly\b", re.IGNORECASE),
        "External survey or magazine citation is outside Brand Brief evidence.",
        "External publication / survey report (unprovided)",
    ),
]


def _normalize_number(num_str: str) -> float:
    return float(num_str.replace(",", "").strip())


def verify_claims(
    draft_text: str,
    brand_brief: dict[str, Any],
    tour_id: str | None = None,
    originality_result: dict[str, Any] | None = None,
    human_reviewed: bool = False,
) -> dict[str, Any]:
    """
    Verify factual claims, banned phrases, truthful disclosure, and external unverifiable statements.

    Never treats the Brand Brief as proof of external rankings, surveys, or third-party facts.
    """
    tours_by_id = {t["id"]: t for t in brand_brief["verified_tours"]}
    tour = tours_by_id.get(tour_id) if tour_id else None
    text_lower = draft_text.lower()

    claim_checks: list[dict[str, Any]] = []
    has_wrong = False
    has_unverifiable = False
    has_minor_gap = False

    # 1. Truthful AI disclosure check
    pending_line = brand_brief.get(
        "pending_disclosure_line",
        "AI-assisted draft: Generated with AI assistance; pending human editorial review.",
    )
    approved_line = brand_brief.get(
        "approved_disclosure_line",
        brand_brief["mandatory_disclosure_line"],
    )
    has_approved_line = approved_line in draft_text
    has_pending_line = pending_line in draft_text

    if has_approved_line and not human_reviewed:
        has_wrong = True
        disclosure_present = False
        claim_checks.append(
            {
                "claim": "AI disclosure truthfulness",
                "status": "Wrong",
                "reason": "Draft claims 'reviewed by a human editor' before human approval actually occurred.",
                "evidence_reference": "brand_brief.json (pending_disclosure_line)",
                "expected": pending_line,
            }
        )
    elif has_approved_line and human_reviewed:
        disclosure_present = True
        claim_checks.append(
            {
                "claim": "AI disclosure line (human-reviewed)",
                "status": "Correct",
                "reason": "Verbatim post-review AI disclosure matches approved_disclosure_line.",
                "evidence_reference": "brand_brief.json (approved_disclosure_line)",
                "expected": approved_line,
            }
        )
    elif has_pending_line:
        disclosure_present = True
        claim_checks.append(
            {
                "claim": "AI disclosure line (pending review)",
                "status": "Correct",
                "reason": "Truthful pre-approval AI disclosure present; awaits manager sign-off.",
                "evidence_reference": "brand_brief.json (pending_disclosure_line)",
                "expected": pending_line,
            }
        )
    else:
        disclosure_present = False
        has_minor_gap = True
        claim_checks.append(
            {
                "claim": "AI disclosure line",
                "status": "Partly correct",
                "reason": "Mandatory AI-assistance disclosure line is missing.",
                "evidence_reference": "brand_brief.json (pending_disclosure_line)",
                "expected": pending_line if not human_reviewed else approved_line,
            }
        )

    # 2. Banned claims check
    for banned in brand_brief.get("banned_claims", []):
        if banned.lower() in text_lower:
            has_wrong = True
            claim_checks.append(
                {
                    "claim": banned,
                    "status": "Wrong",
                    "reason": f"Prohibited/false brand claim '{banned}' is banned by the Brand Brief.",
                    "evidence_reference": "brand_brief.json (banned_claims)",
                    "expected": "Remove prohibited claim",
                }
            )

    # 3. Style clichés check
    for cliche in STYLE_CLICHES:
        if cliche in text_lower:
            has_minor_gap = True
            claim_checks.append(
                {
                    "claim": f"Style cliché: '{cliche}'",
                    "status": "Partly correct",
                    "reason": f"Uses discouraged travel cliché '{cliche}'.",
                    "evidence_reference": "brand_brief.json (brand_voice.avoid)",
                    "expected": "Replace with grounded Kochi detail",
                }
            )

    # 4. Tour logistics checks (price, duration, guest capacity)
    verified_prices = {t["price_inr"] for t in brand_brief["verified_tours"]}
    verified_durations = {t["duration_hours"] for t in brand_brief["verified_tours"]}
    max_overall_cap = brand_brief["verified_facts"]["max_group_cap_overall"]

    price_matches = re.findall(r"(?:₹|INR\s*)([\d,]+)", draft_text, flags=re.IGNORECASE)
    if tour:
        expected_price = tour["price_inr"]
        if not price_matches:
            has_minor_gap = True
            claim_checks.append(
                {
                    "claim": "Tour price",
                    "status": "Partly correct",
                    "reason": f"Price omitted for {tour['id']}.",
                    "evidence_reference": f"brand_brief.json ({tour['id']}.price_inr)",
                    "expected": f"₹{expected_price:,}",
                }
            )
        else:
            for pm in price_matches:
                val = int(_normalize_number(pm))
                if val == expected_price:
                    claim_checks.append(
                        {
                            "claim": f"₹{val:,}",
                            "status": "Correct",
                            "reason": f"Matches {tour['id']} official price.",
                            "evidence_reference": f"brand_brief.json ({tour['id']}.price_inr)",
                            "expected": f"₹{expected_price:,}",
                        }
                    )
                else:
                    has_wrong = True
                    claim_checks.append(
                        {
                            "claim": f"₹{val:,}",
                            "status": "Wrong",
                            "reason": f"Contradicts {tour['id']} official price ₹{expected_price:,}.",
                            "evidence_reference": f"brand_brief.json ({tour['id']}.price_inr)",
                            "expected": f"₹{expected_price:,}",
                        }
                    )
    elif price_matches:
        for pm in price_matches:
            val = int(_normalize_number(pm))
            if val not in verified_prices:
                has_wrong = True
                claim_checks.append(
                    {
                        "claim": f"₹{val:,}",
                        "status": "Wrong",
                        "reason": "Price does not match any verified SpiceCoast Journeys tour.",
                        "evidence_reference": "brand_brief.json (verified_tours)",
                        "expected": str(sorted(verified_prices)),
                    }
                )

    duration_matches = re.findall(
        r"\b(\d+(?:\.\d+)?)\s*(?:[- ]|[a-z]+\s+)hours?",
        draft_text,
        flags=re.IGNORECASE,
    )
    lead_time_matches = re.findall(
        r"(\d+)\s*[- ]?hours?(?:\s*(?:'|’)?s?\s*(?:notice|ahead|before|(?:in\s+)?advance))",
        draft_text,
        flags=re.IGNORECASE,
    )
    filtered_durations = []
    for d in duration_matches:
        is_only_lead = (
            d == "24"
            and len(lead_time_matches) > 0
            and (tour is None or tour["duration_hours"] != 24.0)
            and re.search(
                r"\b24\s*[- ]?hours?(?!\s*(?:'|’)?s?\s*(?:notice|ahead|before|(?:in\s+)?advance))\b",
                draft_text,
                flags=re.IGNORECASE,
            )
            is None
        )
        if not is_only_lead:
            filtered_durations.append(d)

    if tour:
        expected_dur = tour["duration_hours"]
        if not filtered_durations and "two and a half hours" not in text_lower:
            has_minor_gap = True
            claim_checks.append(
                {
                    "claim": "Tour duration",
                    "status": "Partly correct",
                    "reason": f"Duration omitted for {tour['id']}.",
                    "evidence_reference": f"brand_brief.json ({tour['id']}.duration_hours)",
                    "expected": f"{expected_dur} hours",
                }
            )
        else:
            for dm in filtered_durations:
                val = _normalize_number(dm)
                if abs(val - expected_dur) < 1e-6:
                    claim_checks.append(
                        {
                            "claim": f"{dm} hours",
                            "status": "Correct",
                            "reason": f"Matches {tour['id']} official duration.",
                            "evidence_reference": f"brand_brief.json ({tour['id']}.duration_hours)",
                            "expected": f"{expected_dur} hours",
                        }
                    )
                else:
                    has_wrong = True
                    claim_checks.append(
                        {
                            "claim": f"{dm} hours",
                            "status": "Wrong",
                            "reason": f"Contradicts {tour['id']} duration ({expected_dur} hours).",
                            "evidence_reference": f"brand_brief.json ({tour['id']}.duration_hours)",
                            "expected": f"{expected_dur} hours",
                        }
                    )
    elif filtered_durations:
        for dm in filtered_durations:
            val = _normalize_number(dm)
            if val not in verified_durations:
                has_wrong = True
                claim_checks.append(
                    {
                        "claim": f"{dm} hours",
                        "status": "Wrong",
                        "reason": "Duration does not match any verified tour.",
                        "evidence_reference": "brand_brief.json (verified_tours)",
                        "expected": str(sorted(verified_durations)),
                    }
                )

    guest_matches = re.findall(r"\b(\d+)\s+(?:guests?|paddlers?)\b", draft_text, flags=re.IGNORECASE)
    if tour:
        expected_cap = tour["max_guests"]
        for gm in guest_matches:
            val = int(gm)
            if val == expected_cap:
                claim_checks.append(
                    {
                        "claim": f"{val} guests",
                        "status": "Correct",
                        "reason": f"Matches {tour['id']} maximum group cap.",
                        "evidence_reference": f"brand_brief.json ({tour['id']}.max_guests)",
                        "expected": f"max {expected_cap} guests",
                    }
                )
            else:
                has_wrong = True
                claim_checks.append(
                    {
                        "claim": f"{val} guests",
                        "status": "Wrong",
                        "reason": f"Exceeds/contradicts {tour['id']} cap of {expected_cap} guests.",
                        "evidence_reference": f"brand_brief.json ({tour['id']}.max_guests)",
                        "expected": f"max {expected_cap} guests",
                    }
                )
    else:
        for gm in guest_matches:
            val = int(gm)
            if val > max_overall_cap:
                has_wrong = True
                claim_checks.append(
                    {
                        "claim": f"{val} guests",
                        "status": "Wrong",
                        "reason": f"Exceeds SpiceCoast overall maximum group cap ({max_overall_cap}).",
                        "evidence_reference": "brand_brief.json (verified_facts.max_group_cap_overall)",
                        "expected": f"<= {max_overall_cap}",
                    }
                )

    # 5. External percentage / ranking / timetable claims (Brand Brief never proves external claims)
    verified_share = str(brand_brief["verified_facts"]["community_revenue_share_percent"])
    for pct_match in re.findall(r"\b(\d+(?:\.\d+)?)\s*%", draft_text):
        if pct_match == verified_share:
            claim_checks.append(
                {
                    "claim": f"{pct_match}% community share",
                    "status": "Correct",
                    "reason": "Matches audited 80% community revenue share in Brand Brief.",
                    "evidence_reference": "brand_brief.json (verified_facts.community_revenue_share_percent)",
                    "expected": "80%",
                }
            )
        elif f"{pct_match}% carbon neutral" in text_lower or f"{pct_match}% off" in text_lower:
            continue
        else:
            has_unverifiable = True
            claim_checks.append(
                {
                    "claim": f"{pct_match}% external metric",
                    "status": "Unverifiable",
                    "reason": "External percentage claim is unsupported; Brand Brief is not proof of external statistics.",
                    "evidence_reference": "External source required (not in Brand Brief)",
                    "expected": "Human verification or removal required",
                }
            )

    for pattern, reason, evidence_ref in UNVERIFIABLE_PATTERNS:
        m = pattern.search(draft_text)
        if m:
            has_unverifiable = True
            claim_checks.append(
                {
                    "claim": m.group(0),
                    "status": "Unverifiable",
                    "reason": reason,
                    "evidence_reference": evidence_ref,
                    "expected": "Escalate to human editor or remove unverified external claim",
                }
            )

    # 6. Originality gate linkage
    similarity_risk = bool(originality_result and originality_result.get("similarity_risk"))
    if similarity_risk:
        has_wrong = True

    if has_wrong:
        overall_score = "Wrong"
    elif has_unverifiable:
        overall_score = "Unverifiable"
    elif has_minor_gap:
        overall_score = "Partly correct"
    else:
        overall_score = "Correct"

    return {
        "overall_score": overall_score,
        "disclosure_present": disclosure_present,
        "claim_checks": claim_checks,
        "similarity_risk": similarity_risk,
        "matched_sources": originality_result.get("matched_sources", []) if originality_result else [],
        "flagged_spans": originality_result.get("flagged_spans", []) if originality_result else [],
        "rewrite_required": similarity_risk,
        "human_escalation_required": has_unverifiable or bool(originality_result and originality_result.get("human_review_required")),
    }
