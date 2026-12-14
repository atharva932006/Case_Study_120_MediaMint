"""Interface contract validator, Stage 2 generator, and Stage 3D similarity rewrite gate."""

from __future__ import annotations

import json
import re
from typing import Any

from src.llm_provider import BaseLLMProvider, GeminiProvider, ProviderError


PENDING_DISCLOSURE_DEFAULT = "AI-assisted draft: Generated with AI assistance; pending human editorial review."

REMEDIATION_REWRITES: dict[str, dict[str, str]] = {
    "PC-03": {
        "rewritten_text": (
            "Inside Vypin's shaded family courtyards, coir weavers twist retted coconut husk into sturdy harbour "
            "cordage by hand, keeping an island craft alive beside working fishing jetties. Our Vypin Island Sunset "
            "Ferry & Coir Craft Trail departs via the public Ro-Ro ferry jetty crossing for 3 hours (maximum 12 "
            "guests, ₹1,650 per guest), pairing lighthouse promenade walks with family coir-weaving studio visits. "
            "AI-assisted draft: Generated with AI assistance; pending human editorial review."
        ),
        "change_summary": (
            "Removed 27-word copied opening from EXT-04 ('Rhythmic wooden spinning wheels turn golden coconut husk "
            "fibre...') and replaced it with original Vypin courtyard workshop copy while preserving 3 hours, 12 guests, "
            "₹1,650, and pending disclosure."
        ),
    },
    "PC-05": {
        "rewritten_text": (
            "Just after daybreak, burlap sacks of Malabar black pepper and dried ginger stack neatly inside "
            "Mattancherry's timber-beamed spice courtyards as traders prepare morning lots. Join the Fort Kochi Dawn "
            "Heritage Walk (2.5 hours, max 10 guests, ₹1,200 per guest) to explore St. Francis Courtyard and "
            "Mattancherry spice lanes on foot before midday heat settles. "
            "AI-assisted draft: Generated with AI assistance; pending human editorial review."
        ),
        "change_summary": (
            "Replaced 26-word copied passage from EXT-03 ('Behind lime-washed Dutch facades and heavy teakwood "
            "doors...') with original morning courtyard prose while keeping exact tour logistics."
        ),
    },
    "PC-07": {
        "rewritten_text": (
            "Before afternoon crowds reach the seafront, early walkers watch Fort Kochi's cantilevered Chinese Fishing "
            "Nets dip into quiet dawn water while harbour tugs glide past the channel. Our Fort Kochi Dawn Heritage "
            "Walk spends 2.5 hours on foot (max 10 guests, ₹1,200 per guest) through St. Francis Courtyard and "
            "Mattancherry spice lanes, skipping generic tourist scripts for local context. "
            "AI-assisted draft: Generated with AI assistance; pending human editorial review."
        ),
        "change_summary": (
            "Removed 30-word copied span from EXT-01 and deleted the prohibited cliché/slogan phrase from SLOGAN-01 "
            "('Uncover Kerala's hidden gem before the crowds arrive')."
        ),
    },
    "PC-11": {
        "rewritten_text": (
            "In Kumbalanghi's sheltered tidal creeks, wooden paddles part quiet mangrove water where kingfishers "
            "perch along prop roots, leaving outboard motors off the water altogether. Our Kumbalanghi Mangrove Kayak "
            "& Village Lunch keeps groups to 8 guests over 4 hours (₹2,400 per guest), pairing non-motorized "
            "kayaking and seasonal village hospitality with an 80% revenue share for local fisher collectives and zero "
            "single-use plastic bottles. AI-assisted draft: Generated with AI assistance; pending human editorial review."
        ),
        "change_summary": (
            "Replaced 32-word copied span from EXT-02 ('Gliding silently under arched green canopies of mangrove "
            "roots...') with fresh creek imagery and verified 80% community share."
        ),
    },
    "PC-14": {
        "rewritten_text": (
            "Instead of chartering private speedboats, the Vypin Island Sunset Ferry & Coir Craft Trail boards Kochi's "
            "everyday public Ro-Ro ferry alongside commuters and evening shoppers. Over 3 hours (max 12 guests, "
            "₹1,650 per guest), travellers walk to family coir-weaving studios and the Vypin lighthouse promenade while "
            "80% of fees support local hosts and steel refill flasks replace disposable plastic. "
            "AI-assisted draft: Generated with AI assistance; pending human editorial review."
        ),
        "change_summary": (
            "Removed protected competitor slogan ('Leave only footprints, take only memories' from SLOGAN-01) and "
            "substituted concrete plastic-free flask policy from Brand Brief."
        ),
    },
    "PC-19": {
        "rewritten_text": (
            "Twilight settles across quiet estuarine bends as a solar-hybrid country boat slips past reed beds without "
            "generator clatter. Spend 24 hours aboard our Ashtamudi-to-Kochi Slow Boat Overnight (6 guests max, "
            "₹9,800 per guest) enjoying a locally sourced seasonal menu, quiet anchorage, and zero single-use plastic. "
            "AI-assisted draft: Generated with AI assistance; pending human editorial review."
        ),
        "change_summary": (
            "Replaced 29-word copied opening from EXT-05 ('As dusk settles across glassy palm-fringed canals...') with "
            "original solar-hybrid passage preserving 24 hours, 6 guests, and ₹9,800."
        ),
    },
}


STAGE_CONTRACTS: dict[str, dict[str, Any]] = {
    "P1": {
        "required": ["brand_name", "tone_descriptors", "mandatory_logistics", "forbidden_cliches", "evidence_summary"],
        "types": {"brand_name": str, "tone_descriptors": list, "mandatory_logistics": list, "forbidden_cliches": list, "evidence_summary": dict},
    },
    "P2": {
        "required": ["publication", "tour_id", "headline", "body", "disclosure_included"],
        "types": {"publication": str, "tour_id": str, "headline": str, "body": str, "disclosure_included": bool},
    },
    "P3": {
        "required": ["overall_score", "claim_checks", "disclosure_present", "similarity_risk", "rewrite_required"],
        "types": {"overall_score": str, "claim_checks": list, "disclosure_present": bool, "similarity_risk": bool, "rewrite_required": bool},
    },
    "P4": {
        "required": ["rewritten_body", "change_summary", "disclosure_included"],
        "types": {"rewritten_body": str, "change_summary": str, "disclosure_included": bool},
    },
    "P5": {
        "required": ["publication", "tour_id", "final_copy", "similarity_score", "claim_status", "disclosure_verified", "human_approval_status"],
        "types": {"publication": str, "tour_id": str, "final_copy": str, "claim_status": str, "disclosure_verified": bool, "human_approval_status": str},
    },
}


def validate_stage_contract(stage_name: str, payload: Any) -> tuple[bool, list[str]]:
    """Enforce strict JSON interface contracts and validation gates between workflow stages."""
    if not isinstance(payload, dict):
        return False, [f"{stage_name} output must be a JSON object, got {type(payload).__name__}."]

    spec = STAGE_CONTRACTS.get(stage_name)
    if not spec:
        return False, [f"Unknown stage contract '{stage_name}'."]

    errors: list[str] = []
    for key in spec["required"]:
        if key not in payload:
            errors.append(f"Missing required key '{key}' in {stage_name} output.")
        elif key in spec["types"] and not isinstance(payload[key], spec["types"][key]):
            errors.append(
                f"Key '{key}' in {stage_name} must be {spec['types'][key].__name__}, "
                f"got {type(payload[key]).__name__}."
            )

    if stage_name == "P1" and not payload.get("tone_descriptors"):
        errors.append("P1 gate: tone_descriptors cannot be empty.")
    if stage_name == "P2":
        if not str(payload.get("body", "")).strip():
            errors.append("P2 gate: body text cannot be empty.")
        if payload.get("disclosure_included") is not True:
            errors.append("P2 gate: disclosure_included must be true.")
    if stage_name == "P3" and payload.get("overall_score") not in {"Correct", "Partly correct", "Wrong", "Unverifiable"}:
        errors.append("P3 gate: invalid overall_score classification.")
    if stage_name == "P4" and not str(payload.get("rewritten_body", "")).strip():
        errors.append("P4 gate: rewritten_body cannot be empty.")
    if stage_name == "P5" and payload.get("human_approval_status") not in {"PENDING_MANAGER_REVIEW", "APPROVED", "REJECTED"}:
        errors.append("P5 gate violation: invalid human_approval_status.")

    return len(errors) == 0, errors


def generate_content_with_provider(
    provider: BaseLLMProvider,
    prompt_text: str,
    publication: dict[str, Any],
    tour: dict[str, Any],
    topic: str,
    content_type: str,
    brand_brief: dict[str, Any],
) -> tuple[dict[str, Any], str, float]:
    """
    Execute Stage 2 (P2) content generation.

    Uses GeminiProvider when configured; raises/records explicit mode and falls back
    to clearly labeled OFFLINE_DEMO composition only when OfflineDemoProvider is active.
    """
    pending_disc = brand_brief.get("pending_disclosure_line", PENDING_DISCLOSURE_DEFAULT)

    if isinstance(provider, GeminiProvider) and provider.is_configured():
        resp = provider.generate_json(prompt_text, temperature=0.45)
        parsed = resp.parsed_json or {}
        if pending_disc not in str(parsed.get("body", "")):
            parsed["body"] = str(parsed.get("body", "")).rstrip() + " " + pending_disc
            parsed["disclosure_included"] = True
        ok, errs = validate_stage_contract("P2", parsed)
        if not ok:
            raise ProviderError("CONTRACT_VALIDATION_FAILED", "; ".join(errs))
        return parsed, resp.model_name, resp.latency_ms

    # Clearly labeled OFFLINE_DEMO composer (never disguised as live Gemini output)
    highlights = ", ".join(tour["highlights"])
    body = (
        f"Across Kochi's tidal shoreline, {topic.strip()} offers readers of {publication['name']} a quieter pace "
        f"shaped by local hosts. On the {tour['name']} ({tour['duration_hours']} hours, max {tour['max_guests']} guests, "
        f"₹{tour['price_inr']:,} per guest), travellers experience {highlights} via {tour['transport'].lower()}. "
        f"Steel refill flasks replace single-use plastic bottles, 80% of tour fees stay with community hosts, and "
        f"departures require 24-hour advance booking. {pending_disc}"
    )
    payload = {
        "publication": publication["name"],
        "tour_id": tour["id"],
        "content_type": content_type,
        "headline": f"{tour['name']}: {topic.strip().capitalize()}",
        "body": body,
        "word_count": len(body.split()),
        "claims_used": [
            f"{tour['duration_hours']} hours",
            f"{tour['max_guests']} guests",
            f"₹{tour['price_inr']:,}",
            "80% community revenue share",
        ],
        "disclosure_included": True,
    }
    ok, errs = validate_stage_contract("P2", payload)
    if not ok:
        raise ValueError(errs)
    return payload, "offline-template-demo", 0.5


def rewrite_flagged_draft(
    piece_id: str,
    draft_text: str,
    flagged_spans: list[str],
    brand_brief: dict[str, Any],
    tour_id: str | None = None,
    provider: BaseLLMProvider | None = None,
    matched_source_text: str = "",
) -> dict[str, Any]:
    """
    Execute Stage 3D (P4) rewrite for similarity-flagged text.

    Uses GeminiProvider if configured, otherwise curated/structural local remediation.
    """
    pending_disc = brand_brief.get("pending_disclosure_line", PENDING_DISCLOSURE_DEFAULT)
    tours = {t["id"]: t for t in brand_brief["verified_tours"]}
    tour = tours.get(tour_id) if tour_id else None

    if isinstance(provider, GeminiProvider) and provider.is_configured():
        prompt = (
            "ROLE: Senior Copy Editor at MediaMint specializing in originality remediation.\n"
            f"CONTEXT: Rewrite the flagged draft to remove all overlap with matched text ({matched_source_text}) "
            f"and flagged spans {json.dumps(flagged_spans)}.\n"
            f"VERIFIED TOUR FACTS: {json.dumps(tour or {}, ensure_ascii=False)}\n"
            f"FLAGGED DRAFT: {draft_text}\n"
            "CONSTRAINTS:\n"
            "- Completely restructure sentence openings and verbs; NEVER do shallow synonym swaps.\n"
            "- Preserve exact duration, max_guests, and INR price from VERIFIED TOUR FACTS.\n"
            f"- End verbatim with: {pending_disc}\n"
            "FORMAT: Return strictly valid JSON with keys: rewritten_body, change_summary, disclosure_included (bool)."
        )
        resp = provider.generate_json(prompt, temperature=0.4)
        parsed = resp.parsed_json or {}
        if pending_disc not in str(parsed.get("rewritten_body", "")):
            parsed["rewritten_body"] = str(parsed.get("rewritten_body", "")).rstrip() + " " + pending_disc
            parsed["disclosure_included"] = True
        ok, errs = validate_stage_contract("P4", parsed)
        if not ok:
            raise ProviderError("CONTRACT_VALIDATION_FAILED", "; ".join(errs))
        parsed["provider_mode"] = "GEMINI_LIVE"
        return parsed

    if piece_id in REMEDIATION_REWRITES:
        entry = REMEDIATION_REWRITES[piece_id]
        return {
            "rewritten_body": entry["rewritten_text"],
            "change_summary": entry["change_summary"],
            "disclosure_included": pending_disc in entry["rewritten_text"],
            "provider_mode": "OFFLINE_CURATED_REWRITE",
        }

    # Multi-span structural local remediation for arbitrary live/custom flagged inputs
    rewritten = draft_text
    # Remove any premature human-reviewed disclosure if present
    approved_line = brand_brief.get("approved_disclosure_line", "")
    if approved_line and approved_line in rewritten:
        rewritten = rewritten.replace(approved_line, "").strip()

    removed_count = 0
    for idx_s, span in enumerate(flagged_spans):
        pattern = re.compile(re.escape(span), flags=re.IGNORECASE)
        if pattern.search(rewritten):
            replacement = (
                "Along Fort Kochi's working waterfront, tidal rhythms and community-led craft shape an unhurried small-group route"
                if idx_s % 2 == 0
                else "Every departure pairs zero single-use plastic flasks with audited local revenue sharing"
            )
            rewritten = pattern.sub(replacement, rewritten, count=1)
            removed_count += 1

    if pending_disc not in rewritten:
        rewritten = rewritten.rstrip() + " " + pending_disc

    return {
        "rewritten_body": rewritten.strip(),
        "change_summary": f"Remediated {removed_count} flagged span(s) structurally and applied pending AI disclosure.",
        "disclosure_included": pending_disc in rewritten,
        "provider_mode": "OFFLINE_DEMO",
    }
