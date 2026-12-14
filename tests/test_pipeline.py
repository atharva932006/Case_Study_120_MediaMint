"""Comprehensive automated test suite for MediaMint Case Study 120 (Variant E)."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from src.claim_verifier import verify_claims  # noqa: E402
from src.database import MediaMintDatabase  # noqa: E402
from src.llm_provider import GeminiProvider, ProviderError  # noqa: E402
from src.pipeline import MediaMintPipeline  # noqa: E402
from src.rewriter_gate import validate_stage_contract  # noqa: E402
from src.similarity_engine import check_originality, longest_common_phrase  # noqa: E402


class TestMediaMintPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp_dir = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls.tmp_dir.name, "test_mediamint.db")
        cls.pipeline = MediaMintPipeline(os.path.join(BASE_DIR, "data"), db_path=cls.db_path)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp_dir.cleanup()

    def test_01_prompt_library_six_blocks_and_contracts(self) -> None:
        with open(os.path.join(BASE_DIR, "prompts", "prompt_templates.json"), "r", encoding="utf-8") as f:
            lib = json.load(f)
        self.assertEqual(len(lib["prompts"]), 5)
        self.assertGreaterEqual(len(lib["version_history"]), 2)
        for p in lib["prompts"]:
            blocks = p["six_blocks"]
            for req in ("role", "context", "task", "constraints", "examples", "format"):
                self.assertIn(req, blocks)
            self.assertTrue(any("NEGATIVE CONSTRAINT" in c for c in blocks["constraints"]))
            self.assertIn("interface_contract", p)
            for ck in ("input_schema", "output_schema", "required_fields", "validation_rules", "error_conditions"):
                self.assertIn(ck, p["interface_contract"])

    def test_02_stage1_voice_analysis_grounded_in_samples(self) -> None:
        profile = self.pipeline.stage1_voice_profile()
        ok, errs = validate_stage_contract("P1", profile)
        self.assertTrue(ok, msg=str(errs))
        self.assertEqual(profile["sample_count"], 3)
        self.assertGreater(profile["avg_sentence_words"], 10)
        self.assertEqual(profile["evidence_summary"]["sample_ids"], ["SAMPLE-01", "SAMPLE-02", "SAMPLE-03"])

    def test_03_json_contract_failure_handling(self) -> None:
        ok, errs = validate_stage_contract("P2", "not-a-dict")
        self.assertFalse(ok)
        self.assertTrue(errs)
        ok2, errs2 = validate_stage_contract("P2", {"publication": "Malabar Wanderer", "body": "", "disclosure_included": False})
        self.assertFalse(ok2)
        self.assertGreaterEqual(len(errs2), 2)
        ok3, _ = validate_stage_contract("P3", {"overall_score": "InvalidLabel", "claim_checks": [], "disclosure_present": True, "similarity_risk": False, "rewrite_required": False})
        self.assertFalse(ok3)

    def test_04_similarity_engine_spans_and_legal_notice(self) -> None:
        a = "a b c d e f g h".split()
        b = "x y c d e f g z".split()
        length, span = longest_common_phrase(a, b)
        self.assertEqual(length, 5)
        self.assertEqual(span, "c d e f g")

        clean_text = (
            "Quiet morning water laps against Fort Kochi jetty stones on our 2.5-hour walk for 10 guests "
            "at ₹1,200 per guest. " + self.pipeline.brand_brief["pending_disclosure_line"]
        )
        res = check_originality(clean_text, self.pipeline.existing_corpus, self.pipeline.sample_posts)
        self.assertFalse(res["similarity_risk"])
        self.assertIn("does not by itself prove plagiarism", res["legal_notice"])

        copied = (
            "Rhythmic wooden spinning wheels turn golden coconut husk fibre into tight, salt-resistant ropes "
            "beneath thatched courtyard roofs, preserving a coastal livelihood passed down across three generations of island artisans."
        )
        res_bad = check_originality(copied, self.pipeline.existing_corpus, self.pipeline.sample_posts)
        self.assertTrue(res_bad["similarity_risk"])
        self.assertIn("EXT-04", res_bad["matched_sources"])
        self.assertTrue(len(res_bad["highlight_spans"]) >= 1)

    def test_05_claim_verifier_truthful_disclosure_and_unverifiable(self) -> None:
        # Premature human-reviewed disclosure must be rejected when human_reviewed=False
        premature = (
            "On the Fort Kochi Dawn Heritage Walk (2.5 hours, max 10 guests, ₹1,200 per guest), walk Mattancherry. "
            + self.pipeline.brand_brief["approved_disclosure_line"]
        )
        res_premature = verify_claims(premature, self.pipeline.brand_brief, tour_id="TOUR-01", human_reviewed=False)
        self.assertEqual(res_premature["overall_score"], "Wrong")

        # Valid once human_reviewed=True
        res_ok = verify_claims(premature, self.pipeline.brand_brief, tour_id="TOUR-01", human_reviewed=True)
        self.assertEqual(res_ok["overall_score"], "Correct")

        # External stat not in brand brief -> Unverifiable
        ext_stat = (
            "Named Top Coastal Experience 2026 by South Asia Travel Weekly, our Fort Kochi Dawn Heritage Walk "
            "(2.5 hours, max 10 guests, ₹1,200 per guest). " + self.pipeline.brand_brief["pending_disclosure_line"]
        )
        res_unv = verify_claims(ext_stat, self.pipeline.brand_brief, tour_id="TOUR-01", human_reviewed=False)
        self.assertEqual(res_unv["overall_score"], "Unverifiable")

    def test_06_api_error_and_rate_limit_handling(self) -> None:
        unconfigured = GeminiProvider(api_key="")
        with self.assertRaises(ProviderError) as ctx:
            unconfigured.generate_json("hello")
        self.assertEqual(ctx.exception.code, "MISSING_API_KEY")

        configured = GeminiProvider(api_key="fake-test-key")
        http_429 = urllib.error.HTTPError(
            url="https://example.com",
            code=429,
            msg="Too Many Requests",
            hdrs={},  # type: ignore[arg-type]
            fp=io.BytesIO(b"RESOURCE_EXHAUSTED"),
        )
        with patch("urllib.request.urlopen", side_effect=http_429):
            with self.assertRaises(ProviderError) as ctx429:
                configured.generate_json("hello")
            self.assertEqual(ctx429.exception.code, "RATE_LIMIT")

        bad_json_body = json.dumps({"candidates": [{"content": {"parts": [{"text": "not-json{"}]}}]}).encode()

        class FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return bad_json_body

        with patch("urllib.request.urlopen", return_value=FakeResp()):
            with self.assertRaises(ProviderError) as ctx_json:
                configured.generate_json("hello")
            self.assertEqual(ctx_json.exception.code, "INVALID_JSON")

    def test_07_20_pieces_flagged_rewritten_and_persisted(self) -> None:
        audit_20 = self.pipeline.run_20_piece_audit(persist=True)
        self.assertEqual(len(audit_20), 20)
        flagged = [r for r in audit_20 if r["flagged_for_copying"]]
        self.assertEqual([r["piece_id"] for r in flagged], ["PC-03", "PC-05", "PC-07", "PC-11", "PC-14", "PC-19"])
        for r in audit_20:
            self.assertLess(r["after_similarity"], 0.35)
            self.assertLess(r["after_longest_words"], 7)
            self.assertEqual(r["after_claim_status"], "Correct")
            self.assertEqual(r["human_approval_status"], "PENDING_MANAGER_REVIEW")

        # Verify SQLite persistence
        cal = self.pipeline.db.list_content_calendar()
        self.assertGreaterEqual(len(cal), 20)
        rewrites = self.pipeline.db.list_rewriting_history()
        self.assertGreaterEqual(len(rewrites), 6)

    def test_08_sqlite_hitl_approval_and_bypass_prevention(self) -> None:
        # Insert a Wrong piece and ensure approval is blocked
        bad_piece = self.pipeline.evaluate_single_piece(
            piece_id="BAD-01",
            text="Fort Kochi walk for ₹850 per guest over 2.5 hours. " + self.pipeline.brand_brief["pending_disclosure_line"],
            publication="Malabar Wanderer",
            tour_id="TOUR-01",
            auto_rewrite=False,
            persist=True,
        )
        self.assertEqual(bad_piece["after_claim_status"], "Wrong")
        with self.assertRaises(ValueError):
            self.pipeline.db.update_manager_decision(
                content_id="BAD-01",
                decision="APPROVED",
                manager_name="Manager",
                notes="Attempt bypass",
                pending_disclosure=self.pipeline.brand_brief["pending_disclosure_line"],
                approved_disclosure=self.pipeline.brand_brief["approved_disclosure_line"],
            )

        # Valid piece PC-03 can be approved and disclosure swaps truthfully
        updated = self.pipeline.db.update_manager_decision(
            content_id="PC-03",
            decision="APPROVED",
            manager_name="Prof. Reviewer",
            notes="Verified rewrite",
            pending_disclosure=self.pipeline.brand_brief["pending_disclosure_line"],
            approved_disclosure=self.pipeline.brand_brief["approved_disclosure_line"],
        )
        self.assertEqual(updated["approval_status"], "APPROVED")
        self.assertIn(self.pipeline.brand_brief["approved_disclosure_line"], updated["final_content"])

    def test_09_30_synthetic_test_cases_agreement(self) -> None:
        audit_30 = self.pipeline.run_30_test_cases(persist=True)
        self.assertEqual(len(audit_30), 30)
        mismatches = [r for r in audit_30 if not r["matches_expected"]]
        self.assertEqual(mismatches, [], msg=f"Mismatched test cases: {mismatches}")
        self.assertEqual(len(self.pipeline.db.list_test_cases()), 30)

    def test_10_generation_and_10_run_reliability(self) -> None:
        gen = self.pipeline.generate_and_evaluate_piece(
            piece_id="GEN-TEST-01",
            topic="early morning net haul at Fort Kochi",
            publication_name="Malabar Wanderer",
            tour_id="TOUR-01",
            content_type="Print & Digital Feature",
        )
        self.assertEqual(gen["after_claim_status"], "Correct")
        self.assertEqual(gen["human_approval_status"], "PENDING_MANAGER_REVIEW")

        runs = self.pipeline.run_10_reliability_checks(persist=True)
        self.assertEqual(len(runs), 10)
        self.assertEqual(len(self.pipeline.db.list_reliability_runs()), 10)

    def test_11_demo_handler_routes_in_process(self) -> None:
        from app import demo_server

        # Isolate demo_server.PIPELINE onto our test pipeline
        orig_pipeline = demo_server.PIPELINE
        demo_server.PIPELINE = self.pipeline
        try:
            class FakeSocket:
                def __init__(self, req_bytes: bytes) -> None:
                    self._r = io.BytesIO(req_bytes)
                    self._w = io.BytesIO()

                def makefile(self, mode: str, *args, **kwargs):
                    return self._r if "r" in mode else self._w

                def sendall(self, data: bytes) -> None:
                    self._w.write(data)

            def call_handler(raw_http: bytes) -> tuple[str, bytes]:
                sock = FakeSocket(raw_http)
                demo_server.DemoHandler(sock, ("127.0.0.1", 9999), None)
                raw_resp = sock._w.getvalue()
                head, body = raw_resp.split(b"\r\n\r\n", 1)
                return head.decode("utf-8", errors="replace"), body

            h_boot, b_boot = call_handler(b"GET /api/bootstrap HTTP/1.1\r\nHost: localhost\r\n\r\n")
            self.assertIn("200 OK", h_boot)
            boot = json.loads(b_boot.decode("utf-8"))
            self.assertIn("calendar_db", boot)
            self.assertIn("tool_comparison", boot)

            gen_payload = json.dumps({
                "piece_id": "LIVE-UI-01",
                "topic": "quiet sunrise walk near Mattancherry",
                "publication": "Malabar Wanderer",
                "tour_id": "TOUR-01",
                "content_type": "Print & Digital Feature",
            }).encode("utf-8")
            h_gen, b_gen = call_handler(
                b"POST /api/generate HTTP/1.1\r\nHost: localhost\r\nContent-Type: application/json\r\nContent-Length: "
                + str(len(gen_payload)).encode()
                + b"\r\n\r\n"
                + gen_payload
            )
            self.assertIn("200 OK", h_gen)
            gen_data = json.loads(b_gen.decode("utf-8"))
            self.assertEqual(gen_data["human_approval_status"], "PENDING_MANAGER_REVIEW")

            app_payload = json.dumps({
                "content_id": "LIVE-UI-01",
                "decision": "APPROVED",
                "manager_name": "Viva Examiner",
                "notes": "Verified in demo",
            }).encode("utf-8")
            h_app, b_app = call_handler(
                b"POST /api/approve HTTP/1.1\r\nHost: localhost\r\nContent-Type: application/json\r\nContent-Length: "
                + str(len(app_payload)).encode()
                + b"\r\n\r\n"
                + app_payload
            )
            self.assertIn("200 OK", h_app)
            app_data = json.loads(b_app.decode("utf-8"))
            self.assertEqual(app_data["item"]["approval_status"], "APPROVED")
        finally:
            demo_server.PIPELINE = orig_pipeline


if __name__ == "__main__":
    unittest.main(verbosity=2)
