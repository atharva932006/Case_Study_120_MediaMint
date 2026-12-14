"""Originality, cross-publication similarity, and licence-review engine for MediaMint."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any


DISCLOSURE_PREFIXES = (
    "AI-assisted draft: Generated with AI assistance",
    "AI-assisted content: This draft was generated with AI assistance",
    "Disclosure: Drafted with AI assistance",
)

LEGAL_NOTICE = (
    "Editorial review indicator only: a similarity score measures lexical/phrase overlap "
    "and does not by itself prove plagiarism or copyright infringement."
)

PROTECTED_SLOGANS = [
    "god's own country awaits your footsteps",
    "travel beyond the ordinary, discover the extraordinary",
    "leave only footprints, take only memories",
    "uncover kerala's hidden gem before the crowds arrive",
]

OFFICIAL_ENTITY_PHRASES = [
    "fort kochi dawn heritage walk",
    "kumbalanghi mangrove kayak & village lunch",
    "kumbalanghi mangrove kayak and village lunch",
    "vypin island sunset ferry & coir craft trail",
    "vypin island sunset ferry and coir craft trail",
    "ashtamudi-to-kochi slow boat overnight",
    "ashtamudi to kochi slow boat overnight",
    "spicecoast journeys",
    "chinese fishing nets",
    "st. francis courtyard",
    "st francis courtyard",
    "mattancherry spice lanes",
    "family coir-weaving studios",
    "family coir weaving studios",
    "family coir-weaving studio",
    "vypin lighthouse promenade",
    "lighthouse promenade",
    "local fisher collectives",
    "public ro-ro ferry",
    "public ro ro ferry",
    "steel refill flasks",
    "single-use plastic",
    "per guest",
]

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "before", "by", "for", "from", "has", "in", "into",
    "is", "it", "its", "max", "maximum", "of", "on", "or", "our", "per", "stay", "stays", "that",
    "the", "their", "this", "through", "to", "up", "with", "within", "your", "guests", "guest",
    "hours", "hour", "inr",
}


def strip_disclosure(text: str) -> str:
    """Remove any standardized AI disclosure footer before measuring text originality."""
    earliest = len(text)
    for prefix in DISCLOSURE_PREFIXES:
        idx = text.find(prefix)
        if idx != -1 and idx < earliest:
            earliest = idx
    return text[:earliest].strip()


def mask_official_entities(text: str) -> str:
    """Mask mandatory brand proper nouns and official tour logistics without gluing adjacent words."""
    masked = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    for phrase in OFFICIAL_ENTITY_PHRASES:
        masked = masked.replace(phrase, " __ent__ ")
    # Mask verified numeric logistics (e.g., '2.5 hours', '10 guests', '₹1200') so two articles
    # promoting the same tour with identical official prices/caps are not falsely flagged as copies.
    masked = re.sub(r"(?:₹|inr\s*)\d+", " __ent__ ", masked)
    masked = re.sub(r"\b\d+(?:\.\d+)?\s*(?:hours?|guests?|paddlers?)\b", " __ent__ ", masked)
    return masked


def tokenize(text: str, drop_stopwords: bool = False) -> list[str]:
    """Normalize text into lowercase alphanumeric tokens (preserving __ent__ boundary markers)."""
    normalized = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    tokens = re.findall(r"__ent__|[a-z0-9]+(?:'[a-z0-9]+)?", normalized)
    if drop_stopwords:
        return [t for t in tokens if t != "__ent__" and t not in STOPWORDS]
    return tokens


def make_ngrams(tokens: list[str], n: int) -> list[tuple[str, ...]]:
    """Build contiguous n-grams from a token list, skipping any n-gram crossing an __ent__ boundary."""
    if len(tokens) < n:
        return []
    return [
        tuple(tokens[i : i + n])
        for i in range(len(tokens) - n + 1)
        if "__ent__" not in tokens[i : i + n]
    ]


def cosine_similarity(tokens_a: list[str], tokens_b: list[str]) -> float:
    """Compute term-frequency cosine similarity between two token lists."""
    if not tokens_a or not tokens_b:
        return 0.0
    ca, cb = Counter(tokens_a), Counter(tokens_b)
    common = set(ca.keys()) & set(cb.keys())
    dot = sum(ca[t] * cb[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in ca.values()))
    norm_b = math.sqrt(sum(v * v for v in cb.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def jaccard_ngrams(tokens_a: list[str], tokens_b: list[str], n: int) -> float:
    """Compute Jaccard similarity over word n-grams."""
    sa = set(make_ngrams(tokens_a, n))
    sb = set(make_ngrams(tokens_b, n))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def containment_ngrams(draft_tokens: list[str], ref_tokens: list[str], n: int) -> float:
    """Fraction of shared n-grams relative to the smaller token stream."""
    sa = set(make_ngrams(draft_tokens, n))
    sb = set(make_ngrams(ref_tokens, n))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / min(len(sa), len(sb))


def longest_common_phrase(tokens_a: list[str], tokens_b: list[str]) -> tuple[int, str]:
    """Find the longest contiguous shared word sequence without crossing __ent__ boundaries."""
    if not tokens_a or not tokens_b:
        return 0, ""
    m, n = len(tokens_a), len(tokens_b)
    dp = [0] * (n + 1)
    best_len = 0
    best_end_a = 0
    for i in range(1, m + 1):
        new_dp = [0] * (n + 1)
        for j in range(1, n + 1):
            if tokens_a[i - 1] != "__ent__" and tokens_a[i - 1] == tokens_b[j - 1]:
                new_dp[j] = dp[j - 1] + 1
                if new_dp[j] > best_len:
                    best_len = new_dp[j]
                    best_end_a = i
        dp = new_dp
    if best_len == 0:
        return 0, ""
    span = " ".join(tokens_a[best_end_a - best_len : best_end_a])
    return best_len, span


def _extract_raw_overlap_spans(body: str, ref_text: str, min_words: int = 6) -> list[str]:
    """Locate exact contiguous case-preserving substrings in body shared with ref_text."""
    body_words = list(re.finditer(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)?", body))
    ref_tokens = [w.lower() for w in re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)?", ref_text)]
    if not body_words or not ref_tokens:
        return []
    b_toks = [m.group(0).lower() for m in body_words]
    m, n = len(b_toks), len(ref_tokens)
    dp = [0] * (n + 1)
    best_len = 0
    best_end = 0
    for i in range(1, m + 1):
        new_dp = [0] * (n + 1)
        for j in range(1, n + 1):
            if b_toks[i - 1] == ref_tokens[j - 1]:
                new_dp[j] = dp[j - 1] + 1
                if new_dp[j] > best_len:
                    best_len = new_dp[j]
                    best_end = i
        dp = new_dp
    if best_len < min_words:
        return []
    start_char = body_words[best_end - best_len].start()
    end_char = body_words[best_end - 1].end()
    raw_span = body[start_char:end_char].strip()
    # Skip if the entire raw span is solely an official tour name
    if raw_span.lower() in OFFICIAL_ENTITY_PHRASES:
        return []
    return [raw_span]


@dataclass
class ReferenceMatch:
    source_id: str
    title: str
    source_type: str
    source_text: str
    cosine_sim: float
    jaccard_3gram: float
    containment_5gram: float
    longest_common_words: int
    longest_common_span: str
    raw_highlight_spans: list[str]
    matched_slogans: list[str]
    composite_score: float


def check_originality(
    draft_text: str,
    existing_corpus: list[dict[str, Any]],
    sample_posts: list[dict[str, Any]] | None = None,
    regional_pieces: list[dict[str, Any]] | None = None,
    exclude_piece_id: str | None = None,
    similarity_threshold: float = 0.35,
    min_copied_phrase_words: int = 7,
) -> dict[str, Any]:
    """
    Compare draft_text against existing_corpus, sample_posts, and regional publication pieces.

    Returns similarity scores, matched sources, highlightable spans, flagging reasons,
    and a mandatory non-legal-proof disclaimer.
    """
    body = strip_disclosure(draft_text)
    body_lower = body.lower()
    masked_body = mask_official_entities(body)
    draft_tokens_all = tokenize(masked_body, drop_stopwords=False)
    draft_tokens_content = tokenize(masked_body, drop_stopwords=True)

    references: list[dict[str, str]] = []
    for item in existing_corpus:
        references.append(
            {
                "source_id": item["source_id"],
                "title": item["title"],
                "source_type": item.get("source_type", "Existing Reference"),
                "text": item["text"],
            }
        )
    if sample_posts:
        for sp in sample_posts:
            references.append(
                {
                    "source_id": sp["sample_id"],
                    "title": sp["title"],
                    "source_type": "Internal Brand Sample Post",
                    "text": sp["text"],
                }
            )
    if regional_pieces:
        for rp in regional_pieces:
            pid = rp.get("piece_id") or rp.get("content_id")
            if exclude_piece_id and pid == exclude_piece_id:
                continue
            references.append(
                {
                    "source_id": str(pid),
                    "title": f"{rp.get('publication', 'Regional')}: {rp.get('topic', '')}",
                    "source_type": "Regional Publication Dataset",
                    "text": strip_disclosure(rp.get("draft_text", "")),
                }
            )

    matches: list[ReferenceMatch] = []
    for ref in references:
        masked_ref = mask_official_entities(ref["text"])
        ref_tokens_all = tokenize(masked_ref, drop_stopwords=False)
        ref_tokens_content = tokenize(masked_ref, drop_stopwords=True)

        cos = cosine_similarity(draft_tokens_content, ref_tokens_content)
        jac3 = jaccard_ngrams(draft_tokens_all, ref_tokens_all, 3)
        cont5 = containment_ngrams(draft_tokens_all, ref_tokens_all, 5)
        lcp_len, lcp_span = longest_common_phrase(draft_tokens_all, ref_tokens_all)
        raw_spans = _extract_raw_overlap_spans(body, ref["text"], min_words=min_copied_phrase_words)

        matched_slogans: list[str] = []
        if ref["source_id"] == "SLOGAN-01":
            for slogan in PROTECTED_SLOGANS:
                if slogan in body_lower:
                    matched_slogans.append(slogan)
                    # Find exact-case occurrence in body for UI highlighting
                    idx = body_lower.find(slogan)
                    if idx != -1:
                        raw_spans.append(body[idx : idx + len(slogan)])

        composite = round(max(cont5, 0.55 * cos + 0.45 * jac3), 4)
        if matched_slogans:
            composite = max(composite, 0.85)

        matches.append(
            ReferenceMatch(
                source_id=ref["source_id"],
                title=ref["title"],
                source_type=ref["source_type"],
                source_text=ref["text"],
                cosine_sim=round(cos, 4),
                jaccard_3gram=round(jac3, 4),
                containment_5gram=round(cont5, 4),
                longest_common_words=lcp_len,
                longest_common_span=lcp_span,
                raw_highlight_spans=raw_spans,
                matched_slogans=matched_slogans,
                composite_score=round(composite, 4),
            )
        )

    matches.sort(key=lambda m: (m.composite_score, m.longest_common_words), reverse=True)
    top = matches[0] if matches else None

    flagged_matches = [
        m
        for m in matches
        if (
            m.containment_5gram >= 0.12
            or m.composite_score >= similarity_threshold
            or m.longest_common_words >= min_copied_phrase_words
            or len(m.matched_slogans) > 0
        )
    ]

    similarity_risk = len(flagged_matches) > 0
    if not flagged_matches:
        risk_level = "LOW"
    elif any(
        m.containment_5gram >= 0.35 or m.longest_common_words >= 12 or m.matched_slogans
        for m in flagged_matches
    ):
        risk_level = "HIGH"
    else:
        risk_level = "MEDIUM"

    flagged_spans: list[str] = []
    highlight_spans: list[str] = []
    reasons: list[str] = []
    for fm in flagged_matches:
        if fm.longest_common_words >= min_copied_phrase_words and fm.longest_common_span:
            flagged_spans.append(fm.longest_common_span)
            reasons.append(
                f"{fm.source_id}: {fm.longest_common_words}-word contiguous overlap "
                f"(5-gram={fm.containment_5gram}, composite={fm.composite_score})"
            )
        for sl in fm.matched_slogans:
            if sl not in flagged_spans:
                flagged_spans.append(sl)
            reasons.append(f"{fm.source_id}: protected slogan match ('{sl}')")
        if fm.composite_score >= similarity_threshold and fm.longest_common_words < min_copied_phrase_words and not fm.matched_slogans:
            reasons.append(f"{fm.source_id}: composite similarity {fm.composite_score} >= {similarity_threshold}")
        for hs in fm.raw_highlight_spans:
            if hs not in highlight_spans:
                highlight_spans.append(hs)

    matched_existing_text = " | ".join(
        f"[{fm.source_id}] {fm.source_text}" for fm in flagged_matches
    )

    return {
        "similarity_risk": similarity_risk,
        "originality_status": "FLAGGED" if similarity_risk else "PASS",
        "risk_level": risk_level,
        "max_similarity_score": top.composite_score if top else 0.0,
        "max_cosine_similarity": max((m.cosine_sim for m in matches), default=0.0),
        "max_5gram_containment": max((m.containment_5gram for m in matches), default=0.0),
        "longest_match_words": max((m.longest_common_words for m in matches), default=0),
        "matched_sources": [m.source_id for m in flagged_matches],
        "matched_existing_text": matched_existing_text,
        "reason_for_flagging": "; ".join(reasons) if reasons else "No threshold exceeded",
        "top_source_id": top.source_id if top else None,
        "flagged_spans": flagged_spans,
        "highlight_spans": highlight_spans,
        "rewrite_required": similarity_risk,
        "human_review_required": risk_level == "HIGH" or any(m.matched_slogans for m in flagged_matches),
        "legal_notice": LEGAL_NOTICE,
        "match_details": [
            {
                "source_id": m.source_id,
                "title": m.title,
                "source_type": m.source_type,
                "source_text": m.source_text,
                "composite_score": m.composite_score,
                "cosine_sim": m.cosine_sim,
                "containment_5gram": m.containment_5gram,
                "longest_common_words": m.longest_common_words,
                "longest_common_span": m.longest_common_span,
                "matched_slogans": m.matched_slogans,
            }
            for m in flagged_matches
        ],
    }
