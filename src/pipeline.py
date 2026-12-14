"""End-to-end 4-stage pipeline orchestrating Brand Voice -> Draft -> Audit -> Rewrite/HITL Approval."""

from __future__ import annotations

import json
import os
import re
import time
from collections import Counter
from typing import Any

from src.claim_verifier import verify_claims
from src.database import MediaMintDatabase
from src.llm_provider import BaseLLMProvider, GeminiProvider, get_provider
from src.rewriter_gate import (
    PENDING_DISCLOSURE_DEFAULT,
    generate_content_with_provider,
    rewrite_flagged_draft,
    validate_stage_contract,
)
from src.similarity_engine import check_originality


def load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


class MediaMintPipeline:
    """Implements the 4-stage workflow with interface contracts, SQLite persistence, and validation gates."""

    def __init__(
        self,
        data_dir: str,
        db_path: str | None = None,
        provider: BaseLLMProvider | None = None,
    ) -> None:
        self.data_dir = data_dir
        self.base_dir = os.path.abspath(os.path.join(data_dir, ".."))
        self.brand_brief = load_json(os.path.join(data_dir, "brand_brief.json"))
        self.sample_posts = load_json(os.path.join(data_dir, "sample_posts.json"))
        self.publications = load_json(os.path.join(data_dir, "publications.json"))
        self.existing_corpus = load_json(os.path.join(data_dir, "existing_corpus.json"))
        self.pieces_20 = load_json(os.path.join(data_dir, "content_pieces_20.json"))
        self.test_cases_30 = load_json(os.path.join(data_dir, "test_cases_30.json"))

        resolved_db = db_path or os.path.join(data_dir, "mediamint.db")
        self.db = MediaMintDatabase(resolved_db)
        self.provider = provider or get_provider(self.base_dir)

    def stage1_voice_profile(self, use_llm: bool = False) -> dict[str, Any]:
        """
        Stage 1: Analyze the 3 sample posts to build and validate an evidence-backed brand voice profile.
        """
        sentence_lengths: list[int] = []
        opening_examples: list[str] = []
        vocab_counter: Counter[str] = Counter()
        logistics_hits = {"duration": 0, "guests": 0, "price": 0}

        for sp in self.sample_posts:
            text = sp["text"]
            sents = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
            if sents:
                opening_examples.append(f"{sp['sample_id']}: {sents[0]}")
            for s in sents:
                sentence_lengths.append(len(s.split()))
            words = re.findall(r"[a-z]{4,}", text.lower())
            vocab_counter.update(words)
            if re.search(r"hours?", text, re.IGNORECASE):
                logistics_hits["duration"] += 1
            if re.search(r"guests?", text, re.IGNORECASE):
                logistics_hits["guests"] += 1
            if "₹" in text:
                logistics_hits["price"] += 1

        min_len = min(sentence_lengths) if sentence_lengths else 12
        max_len = max(sentence_lengths) if sentence_lengths else 28
        avg_len = round(sum(sentence_lengths) / len(sentence_lengths), 1) if sentence_lengths else 0.0
        top_terms = [w for w, _ in vocab_counter.most_common(12)]

        profile = {
            "brand_name": self.brand_brief["brand_name"],
            "tone_descriptors": ["warm", "observant", "unhurried", "locally grounded"],
            "opening_pattern": "Sensory Kochi time-of-day or coastal detail before naming the tour",
            "sentence_length_range": [min_len, max_len],
            "avg_sentence_words": avg_len,
            "recurring_vocabulary": top_terms,
            "mandatory_logistics": ["duration_hours", "max_guests", "price_inr"],
            "forbidden_cliches": ["hidden gem", "bucket list", "paradise on earth", "once in a lifetime"],
            "sample_count": len(self.sample_posts),
            "evidence_summary": {
                "sample_ids": [s["sample_id"] for s in self.sample_posts],
                "logistics_coverage_out_of_3": logistics_hits,
                "opening_samples": opening_examples,
            },
            "provider_mode": "GEMINI_LIVE" if (use_llm and isinstance(self.provider, GeminiProvider) and self.provider.is_configured()) else "DETERMINISTIC_TEXT_ANALYSIS",
        }

        if use_llm and isinstance(self.provider, GeminiProvider) and self.provider.is_configured():
            prompt = (
                "ROLE: Senior Brand Strategist at MediaMint in Kochi.\n"
                f"CONTEXT: Analyze these 3 approved sample posts: {json.dumps(self.sample_posts, ensure_ascii=False)}\n"
                "TASK: Extract tone_descriptors (4 strings), opening_pattern, and forbidden_cliches.\n"
                "CONSTRAINTS:\n- Ground strictly in the 3 sample posts.\n- NEGATIVE CONSTRAINT: NEVER invent history or slogans.\n"
                "FORMAT: JSON object with keys brand_name, tone_descriptors, opening_pattern, forbidden_cliches."
            )
            resp = self.provider.generate_json(prompt, temperature=0.2)
            if resp.parsed_json:
                for k in ("tone_descriptors", "opening_pattern"):
                    if k in resp.parsed_json:
                        profile[k] = resp.parsed_json[k]
                profile["llm_model"] = resp.model_name

        # Validation: verify every claimed mandatory logistic is genuinely observed across all 3 samples
        if min(logistics_hits.values()) < len(self.sample_posts):
            raise ValueError("Stage 1 validation failed: sample posts do not uniformly support mandatory logistics.")

        ok, errs = validate_stage_contract("P1", profile)
        if not ok:
            raise ValueError(errs)

        self.db.upsert_brand_profile(self.brand_brief, profile)
        self.db.upsert_sample_posts(self.sample_posts)
        return profile

    def build_p2_prompt(
        self, publication: dict[str, Any], tour: dict[str, Any], topic: str, content_type: str
    ) -> str:
        """Render the 6-block P2 prompt using approved brand brief and voice profile."""
        voice = self.stage1_voice_profile()
        pending_disc = self.brand_brief.get("pending_disclosure_line", PENDING_DISCLOSURE_DEFAULT)
        return (
            f"ROLE: Kochi-based Travel Copywriter at MediaMint writing a {content_type} for {publication['name']} ({publication['format']}).\n"
            f"CONTEXT: Brand={self.brand_brief['brand_name']}. Voice={json.dumps(voice, ensure_ascii=False)}. "
            f"Verified Tour={json.dumps(tour, ensure_ascii=False)}. Topic={topic}.\n"
            f"TASK: Draft an original piece ({publication['target_word_count'][0]}-{publication['target_word_count'][1]} words) "
            f"ending verbatim with '{pending_disc}'.\n"
            "CONSTRAINTS:\n"
            "- Cite exact duration_hours, max_guests, and price_inr.\n"
            "- NEGATIVE CONSTRAINT: NEVER copy 5+ consecutive words from sample posts, corpus, or slogans.\n"
            "- NEGATIVE CONSTRAINT: NEVER fabricate rankings, external survey percentages, or discounts.\n"
            "FORMAT: Strict JSON with keys: publication, tour_id, headline, body, word_count, claims_used, disclosure_included."
        )

    def generate_and_evaluate_piece(
        self,
        piece_id: str,
        topic: str,
        publication_name: str,
        tour_id: str,
        content_type: str = "Regional Travel Article",
        auto_rewrite: bool = True,
    ) -> dict[str, Any]:
        """Run full Stages 1 -> 2 -> 3 -> 4 for a new topic and persist to SQLite."""
        pub = next((p for p in self.publications if p["name"] == publication_name), self.publications[0])
        tour = next((t for t in self.brand_brief["verified_tours"] if t["id"] == tour_id), self.brand_brief["verified_tours"][0])
        prompt_text = self.build_p2_prompt(pub, tour, topic, content_type)

        p2_out, model_used, latency_ms = generate_content_with_provider(
            provider=self.provider,
            prompt_text=prompt_text,
            publication=pub,
            tour=tour,
            topic=topic,
            content_type=content_type,
            brand_brief=self.brand_brief,
        )
        res = self.evaluate_single_piece(
            piece_id=piece_id,
            text=p2_out["body"],
            publication=pub["name"],
            tour_id=tour["id"],
            topic=topic,
            content_type=content_type,
            auto_rewrite=auto_rewrite,
            provider_mode=self.provider.provider_mode,
            persist=True,
        )
        res["generated_headline"] = p2_out.get("headline", "")
        res["generation_model"] = model_used
        res["generation_latency_ms"] = latency_ms
        return res

    def evaluate_single_piece(
        self,
        piece_id: str,
        text: str,
        publication: str,
        tour_id: str | None = None,
        topic: str = "Custom Draft",
        content_type: str = "Regional Travel Article",
        scheduled_date: str = "2027-01-30",
        auto_rewrite: bool = True,
        provider_mode: str | None = None,
        persist: bool = True,
        human_reviewed: bool = False,
    ) -> dict[str, Any]:
        """Run Stage 3 (Originality + Claim Audit) and Stage 4 (Rewrite + Pending Approval Gate)."""
        resolved_mode = provider_mode or self.provider.provider_mode
        pending_disc = self.brand_brief.get("pending_disclosure_line", PENDING_DISCLOSURE_DEFAULT)
        approved_disc = self.brand_brief.get("approved_disclosure_line", self.brand_brief["mandatory_disclosure_line"])

        orig_before = check_originality(
            text,
            self.existing_corpus,
            self.sample_posts,
            regional_pieces=self.pieces_20,
            exclude_piece_id=piece_id,
        )
        claim_before = verify_claims(
            text,
            self.brand_brief,
            tour_id=tour_id,
            originality_result=orig_before,
            human_reviewed=human_reviewed,
        )

        ok_p3, errs_p3 = validate_stage_contract("P3", claim_before)
        if not ok_p3:
            raise ValueError(errs_p3)

        final_text = text
        rewritten = False
        change_summary = "No rewrite needed"
        orig_after = orig_before
        claim_after = claim_before

        if auto_rewrite and orig_before["similarity_risk"]:
            p4_out = rewrite_flagged_draft(
                piece_id=piece_id,
                draft_text=text,
                flagged_spans=orig_before["flagged_spans"],
                brand_brief=self.brand_brief,
                tour_id=tour_id,
                provider=self.provider,
                matched_source_text=orig_before.get("matched_existing_text", ""),
            )
            ok_p4, errs_p4 = validate_stage_contract("P4", p4_out)
            if not ok_p4:
                raise ValueError(errs_p4)

            final_text = p4_out["rewritten_body"]
            change_summary = p4_out["change_summary"]
            rewritten = True

            orig_after = check_originality(
                final_text,
                self.existing_corpus,
                self.sample_posts,
                regional_pieces=self.pieces_20,
                exclude_piece_id=piece_id,
            )
            claim_after = verify_claims(
                final_text,
                self.brand_brief,
                tour_id=tour_id,
                originality_result=orig_after,
                human_reviewed=human_reviewed,
            )

        ready_for_manager = (
            claim_after["overall_score"] == "Correct"
            and not orig_after["similarity_risk"]
            and claim_after["disclosure_present"]
        )
        p5_packet = {
            "publication": publication,
            "tour_id": tour_id or "GENERAL",
            "final_copy": final_text,
            "similarity_score": orig_after["max_similarity_score"],
            "claim_status": claim_after["overall_score"],
            "disclosure_verified": claim_after["disclosure_present"],
            "human_approval_status": "PENDING_MANAGER_REVIEW",
        }
        ok_p5, errs_p5 = validate_stage_contract("P5", p5_packet)
        if not ok_p5:
            raise ValueError(errs_p5)

        approved_final_copy = final_text.replace(pending_disc, approved_disc) if pending_disc in final_text else final_text.rstrip() + " " + approved_disc

        record = {
            "piece_id": piece_id,
            "topic": topic,
            "publication": publication,
            "content_type": content_type,
            "tour_id": tour_id,
            "scheduled_date": scheduled_date,
            "original_text": text,
            "before_similarity": orig_before["max_similarity_score"],
            "before_5gram": orig_before["max_5gram_containment"],
            "before_longest_words": orig_before["longest_match_words"],
            "before_risk_level": orig_before["risk_level"],
            "flagged_for_copying": orig_before["similarity_risk"],
            "matched_sources": orig_before["matched_sources"],
            "matched_existing_text": orig_before["matched_existing_text"],
            "reason_for_flagging": orig_before["reason_for_flagging"],
            "flagged_spans": orig_before["flagged_spans"],
            "highlight_spans": orig_before["highlight_spans"],
            "legal_notice": orig_before["legal_notice"],
            "before_claim_status": claim_before["overall_score"],
            "rewritten": rewritten,
            "change_summary": change_summary,
            "after_similarity": orig_after["max_similarity_score"],
            "after_5gram": orig_after["max_5gram_containment"],
            "after_longest_words": orig_after["longest_match_words"],
            "after_risk_level": orig_after["risk_level"],
            "originality_status": orig_after["originality_status"],
            "after_claim_status": claim_after["overall_score"],
            "disclosure_verified": claim_after["disclosure_present"],
            "disclosure_text": pending_disc,
            "approved_disclosure_text": approved_disc,
            "approved_final_copy": approved_final_copy,
            "ready_for_manager_review": ready_for_manager,
            "human_approval_status": p5_packet["human_approval_status"],
            "final_copy": final_text,
            "claim_checks": claim_after["claim_checks"],
            "brand_voice_status": "ALIGNED",
            "provider_mode": resolved_mode,
        }
        if persist:
            self.db.save_content_evaluation(record)
        return record

    def run_20_piece_audit(self, persist: bool = True) -> list[dict[str, Any]]:
        """Process all 20 content calendar pieces, document copying risk, rewrite flagged text, and persist to SQLite."""
        self.stage1_voice_profile()
        results = []
        for piece in self.pieces_20:
            res = self.evaluate_single_piece(
                piece_id=piece["piece_id"],
                text=piece["draft_text"],
                publication=piece["publication"],
                tour_id=piece["tour_id"],
                topic=piece["topic"],
                content_type=piece.get("content_type", "Regional Travel Article"),
                scheduled_date=piece["scheduled_date"],
                auto_rewrite=True,
                persist=persist,
            )
            results.append(res)
        return results

    def run_30_test_cases(self, persist: bool = True) -> list[dict[str, Any]]:
        """Evaluate all 30 synthetic test cases independently against expected labels and persist to SQLite."""
        audit_rows = []
        for tc in self.test_cases_30:
            orig = check_originality(tc["text"], self.existing_corpus, self.sample_posts)
            # Test cases include approved disclosure wording to test post-review audit rules
            claim = verify_claims(
                tc["text"],
                self.brand_brief,
                tour_id=tc["tour_id"],
                originality_result=orig,
                human_reviewed=True,
            )
            predicted = claim["overall_score"]
            issues = [
                f"{c['claim']}={c['status']} ({c['reason']})"
                for c in claim["claim_checks"]
                if c["status"] != "Correct"
            ]
            if orig["similarity_risk"]:
                issues.append(f"Similarity flagged: {orig['reason_for_flagging']}")

            explanation = "; ".join(issues) if issues else "All brand brief, originality, and disclosure checks passed."
            audit_rows.append(
                {
                    "case_id": tc["case_id"],
                    "category": tc["category"],
                    "publication": tc["publication"],
                    "tour_id": tc["tour_id"],
                    "input": tc["text"],
                    "expected_result": tc["expected_score"],
                    "actual_result": predicted,
                    "status": predicted,
                    "matches_expected": predicted == tc["expected_score"],
                    "similarity_score": orig["max_similarity_score"],
                    "longest_match_words": orig["longest_match_words"],
                    "matched_sources": ";".join(orig["matched_sources"]),
                    "disclosure_present": claim["disclosure_present"],
                    "explanation": explanation,
                    "error_or_hallucination_details": "; ".join(issues) if issues else "None",
                }
            )
        if persist:
            self.db.save_test_cases(audit_rows)
        return audit_rows

    def run_10_reliability_checks(self, persist: bool = True) -> list[dict[str, Any]]:
        """
        Run 10 reliability checks.

        When GeminiProvider is configured, executes 10 live P2 generations on the same input
        and scores JSON validity, claim status, similarity, latency, and output variation.
        Otherwise runs 10 local gate repeatability checks and records live LLM status as PENDING_API_KEY.
        """
        runs: list[dict[str, Any]] = []
        pub = self.publications[0]
        tour = self.brand_brief["verified_tours"][0]
        topic = "Dawn spice godowns and Chinese fishing nets"
        prompt_text = self.build_p2_prompt(pub, tour, topic, pub["format"])

        if isinstance(self.provider, GeminiProvider) and self.provider.is_configured():
            generated_texts: list[str] = []
            for run_idx in range(1, 11):
                err_msg = ""
                exec_status = "SUCCESS"
                valid_json = False
                claim_status = "ERROR"
                sim_status = "ERROR"
                latency_ms = 0.0
                try:
                    p2_out, model_used, latency_ms = generate_content_with_provider(
                        self.provider, prompt_text, pub, tour, topic, pub["format"], self.brand_brief
                    )
                    valid_json = True
                    body = p2_out["body"]
                    generated_texts.append(body)
                    orig = check_originality(body, self.existing_corpus, self.sample_posts)
                    claim = verify_claims(body, self.brand_brief, tour_id=tour["id"], originality_result=orig)
                    claim_status = claim["overall_score"]
                    sim_status = f"{orig['originality_status']} ({orig['max_similarity_score']})"
                except Exception as exc:  # noqa: BLE001
                    exec_status = "FAILED"
                    model_used = self.provider.model_name
                    err_msg = str(exc)

                runs.append(
                    {
                        "run_number": run_idx,
                        "run_scope": "GEMINI_LIVE_P2",
                        "model_name": model_used,
                        "input_id": f"{pub['name']}|{tour['id']}",
                        "execution_status": exec_status,
                        "output_validity": valid_json,
                        "claim_check_results": claim_status,
                        "similarity_check_results": sim_status,
                        "latency_ms": latency_ms,
                        "error_details": err_msg,
                    }
                )
            if persist:
                self.db.save_reliability_runs(runs, clear_scope="GEMINI_LIVE_P2")
            return runs

        # Local deterministic pipeline check (explicitly labeled as local gate repeatability, NOT live LLM)
        for run_idx in range(1, 11):
            t0 = time.perf_counter()
            voice = self.stage1_voice_profile()
            pieces_res = self.run_20_piece_audit(persist=False)
            tc_res = self.run_30_test_cases(persist=False)
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

            passed_after = sum(1 for r in pieces_res if r["ready_for_manager_review"])
            tc_acc = sum(1 for r in tc_res if r["matches_expected"])

            runs.append(
                {
                    "run_number": run_idx,
                    "run_scope": "LOCAL_DETERMINISTIC_GATE",
                    "model_name": "offline-deterministic-pipeline (Live Gemini PENDING GEMINI_API_KEY)",
                    "input_id": "20_PIECES+30_TESTS",
                    "execution_status": "SUCCESS",
                    "output_validity": bool(voice["brand_name"]),
                    "claim_check_results": f"{tc_acc}/{len(tc_res)} expected labels matched",
                    "similarity_check_results": f"{passed_after}/{len(pieces_res)} ready after P4 rewrite",
                    "latency_ms": elapsed_ms,
                    "error_details": "No live Gemini key set; live LLM variation requires GEMINI_API_KEY.",
                }
            )
        if persist:
            self.db.save_reliability_runs(runs, clear_scope="LOCAL_DETERMINISTIC_GATE")
        return runs
