"""Run the complete MediaMint Case Study 120 evaluation, populate SQLite, and export CSV artifacts."""

from __future__ import annotations

import csv
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from src.pipeline import MediaMintPipeline  # noqa: E402


DATA_DIR = os.path.join(BASE_DIR, "data")
RES_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RES_DIR, exist_ok=True)


def write_csv(path: str, fieldnames: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fieldnames})


def main() -> None:
    pipeline = MediaMintPipeline(DATA_DIR)
    voice = pipeline.stage1_voice_profile()
    audit_20 = pipeline.run_20_piece_audit(persist=True)
    audit_30 = pipeline.run_30_test_cases(persist=True)
    rel_10 = pipeline.run_10_reliability_checks(persist=True)

    # 1. Enriched similarity_audit_20.csv with full before/after text & matched text
    sim_rows = []
    for r in audit_20:
        sim_rows.append(
            {
                "piece_id": r["piece_id"],
                "publication": r["publication"],
                "content_type": r["content_type"],
                "tour_id": r["tour_id"],
                "original_text": r["original_text"],
                "matched_source": ";".join(r["matched_sources"]),
                "matched_existing_text": r["matched_existing_text"],
                "before_similarity": r["before_similarity"],
                "before_5gram": r["before_5gram"],
                "before_longest_words": r["before_longest_words"],
                "before_risk_level": r["before_risk_level"],
                "flagged_for_copying": r["flagged_for_copying"],
                "flagged_spans": " | ".join(r["flagged_spans"]),
                "reason_for_flagging": r["reason_for_flagging"],
                "rewritten": r["rewritten"],
                "rewritten_text": r["final_copy"] if r["rewritten"] else "",
                "change_summary": r["change_summary"],
                "after_similarity": r["after_similarity"],
                "after_5gram": r["after_5gram"],
                "after_longest_words": r["after_longest_words"],
                "after_risk_level": r["after_risk_level"],
                "final_verification_status": r["after_claim_status"],
            }
        )
    write_csv(os.path.join(RES_DIR, "similarity_audit_20.csv"), list(sim_rows[0].keys()), sim_rows)

    # 2. Content calendar exported from SQLite (reflects live HITL approvals if any)
    cal_items = pipeline.db.list_content_calendar()
    cal_rows = [
        {
            "content_id": c["content_id"],
            "scheduled_date": c["scheduled_date"],
            "publication": c["publication"],
            "content_type": c["content_type"],
            "tour_id": c["tour_id"],
            "topic": c["topic"],
            "brand_voice_status": c["brand_voice_status"],
            "claim_status": c["claim_status"],
            "originality_status": c["originality_status"],
            "similarity_score": c["similarity_score"],
            "matched_source": c["matched_source"],
            "rewrite_status": c["rewrite_status"],
            "disclosure": c["disclosure"],
            "approval_status": c["approval_status"],
            "provider_mode": c["provider_mode"],
        }
        for c in cal_items
        if c["content_id"].startswith("PC-")
    ]
    write_csv(os.path.join(DATA_DIR, "content_calendar.csv"), list(cal_rows[0].keys()), cal_rows)
    write_csv(os.path.join(RES_DIR, "content_calendar_verified.csv"), list(cal_rows[0].keys()), cal_rows)

    # 3. 30-case audit table with required columns
    write_csv(os.path.join(RES_DIR, "audit_table_30.csv"), list(audit_30[0].keys()), audit_30)

    # 4. 10-run reliability table
    write_csv(os.path.join(RES_DIR, "reliability_10_runs.csv"), list(rel_10[0].keys()), rel_10)

    # 5. Hallucination log
    hallucinations = [
        {
            "log_id": "HAL-01",
            "category": "Fabricated Price / Discount",
            "example_case_id": "TC-11 / TC-16",
            "observed_failure": "Draft quoted '₹850 per guest' or '50% off' instead of verified ₹1,200 / ₹1,650.",
            "root_cause": "v1.0 prompt lacked negative constraints against promotional pricing.",
            "fix_applied": "Added negative constraint in P2 + regex INR price checker in P3 against brand_brief.json.",
            "post_fix_status": "Caught in P3 gate (scored Wrong)",
        },
        {
            "log_id": "HAL-02",
            "category": "Group Capacity Drift",
            "example_case_id": "TC-12",
            "observed_failure": "Draft invited '20 guests' for Kumbalanghi Kayak (brand cap is 8; overall cap is 12).",
            "root_cause": "No per-tour max_guests enforcement in draft verification.",
            "fix_applied": "Added tour-specific max_guests check in P3 claim_verifier.",
            "post_fix_status": "Caught in P3 gate (scored Wrong)",
        },
        {
            "log_id": "HAL-03",
            "category": "Unverified Award / Environmental Claim",
            "example_case_id": "TC-13 / TC-14 / TC-15",
            "observed_failure": "Included 'UNESCO World Heritage award winner', '100% carbon neutral', or 'private luxury yacht'.",
            "root_cause": "LLM default tendency toward travel-brochure puffery.",
            "fix_applied": "Explicit banned_claims list in brand_brief.json + negative constraint in P1/P2 + P3 blocker.",
            "post_fix_status": "Caught in P3 gate (scored Wrong)",
        },
        {
            "log_id": "HAL-04",
            "category": "Unverifiable External Stat / Ranking",
            "example_case_id": "TC-27 / TC-28 / TC-29 / TC-30",
            "observed_failure": "Cited 'Top Coastal Experience 2026', '14.3% mangrove growth', '94% survey', or '4:40 p.m. electric Ro-Ro'.",
            "root_cause": "Plausible-sounding statistics not grounded in the Brand Brief.",
            "fix_applied": "Added unverifiable-pattern detector in P3 distinguishing 80% verified share from external claims.",
            "post_fix_status": "Classified as Unverifiable and escalated for human review",
        },
        {
            "log_id": "HAL-05",
            "category": "Copied Reference Text / Competitor Slogan",
            "example_case_id": "PC-03, PC-05, PC-07, PC-11, PC-14, PC-19",
            "observed_failure": "Drafts reused 26-32 word spans from EXT-01..EXT-05 or slogans from SLOGAN-01.",
            "root_cause": "Single-pass drafting lacked originality comparison and dedicated rewrite loop.",
            "fix_applied": "Built 5-gram + LCS + slogan similarity engine (P3) and dedicated structural rewrite stage (P4).",
            "post_fix_status": "All 6 flagged pieces rewritten; similarity dropped below 0.17",
        },
        {
            "log_id": "HAL-06",
            "category": "Premature / Missing AI Disclosure Line",
            "example_case_id": "TC-23 / TC-26 + Pre-Approval Gate",
            "observed_failure": "Draft omitted mandatory disclosure OR claimed 'reviewed by a human editor' before manager review.",
            "root_cause": "v1.0 treated disclosure as static text rather than truthful state-aware disclosure.",
            "fix_applied": "Separated pending_disclosure_line from approved_disclosure_line; Stage 4 HITL updates disclosure only on Approve.",
            "post_fix_status": "Enforced truthfully in claim_verifier & SQLite update_manager_decision",
        },
    ]
    write_csv(os.path.join(RES_DIR, "hallucination_log.csv"), list(hallucinations[0].keys()), hallucinations)

    flagged = [r for r in audit_20 if r["flagged_for_copying"]]
    tc_matches = sum(1 for r in audit_30 if r["matches_expected"])
    dist: dict[str, int] = {}
    for r in audit_30:
        dist[r["actual_result"]] = dist.get(r["actual_result"], 0) + 1

    print("=== MediaMint Case Study 120 Evaluation Summary ===")
    print(f"SQLite DB: {pipeline.db.db_path} | Provider Mode: {pipeline.provider.provider_mode}")
    print(f"Brand: {voice['brand_name']} | Avg Sentence Words: {voice['avg_sentence_words']} | Samples: {voice['sample_count']}")
    print(f"20-Piece Audit: {len(audit_20)} processed | Flagged for copying risk: {[r['piece_id'] for r in flagged]}")
    print(f"30-Case Audit Agreement: {tc_matches}/{len(audit_30)} matched expected | Distribution: {dist}")
    print(f"10-Run Reliability Scope: {rel_10[0]['run_scope']} ({len(rel_10)} runs)")


if __name__ == "__main__":
    main()
