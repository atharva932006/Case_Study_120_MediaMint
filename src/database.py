"""SQLite persistence layer for MediaMint Case Study 120 (Variant E)."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS brand_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_name TEXT UNIQUE NOT NULL,
    city TEXT NOT NULL,
    brief_json TEXT NOT NULL,
    voice_profile_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sample_posts (
    sample_id TEXT PRIMARY KEY,
    publication TEXT NOT NULL,
    title TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS content_items (
    content_id TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    publication TEXT NOT NULL,
    content_type TEXT NOT NULL,
    tour_id TEXT,
    scheduled_date TEXT,
    draft_text TEXT NOT NULL,
    brand_voice_status TEXT NOT NULL,
    claim_status TEXT NOT NULL,
    originality_status TEXT NOT NULL,
    similarity_score REAL NOT NULL,
    matched_source TEXT,
    rewrite_status TEXT NOT NULL,
    final_content TEXT NOT NULL,
    disclosure TEXT NOT NULL,
    approval_status TEXT NOT NULL,
    provider_mode TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS similarity_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    similarity_score REAL NOT NULL,
    containment_5gram REAL NOT NULL,
    longest_match_words INTEGER NOT NULL,
    risk_level TEXT NOT NULL,
    matched_source TEXT,
    matched_existing_text TEXT,
    flagged_spans_json TEXT NOT NULL,
    reason_for_flagging TEXT,
    legal_notice TEXT NOT NULL,
    checked_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claim_verifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    claim_text TEXT NOT NULL,
    status TEXT NOT NULL,
    reason TEXT NOT NULL,
    evidence_reference TEXT NOT NULL,
    checked_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rewriting_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id TEXT NOT NULL,
    original_text TEXT NOT NULL,
    rewritten_text TEXT NOT NULL,
    change_summary TEXT NOT NULL,
    before_similarity REAL NOT NULL,
    after_similarity REAL NOT NULL,
    provider_mode TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id TEXT NOT NULL,
    stage TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    actor TEXT NOT NULL,
    details TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS test_case_results (
    case_id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    publication TEXT NOT NULL,
    tour_id TEXT,
    input_text TEXT NOT NULL,
    expected_result TEXT NOT NULL,
    actual_result TEXT NOT NULL,
    status TEXT NOT NULL,
    explanation TEXT NOT NULL,
    error_details TEXT,
    similarity_score REAL NOT NULL,
    evaluated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reliability_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_number INTEGER NOT NULL,
    run_scope TEXT NOT NULL,
    model_name TEXT NOT NULL,
    input_id TEXT NOT NULL,
    execution_status TEXT NOT NULL,
    output_validity INTEGER NOT NULL,
    claim_check_result TEXT NOT NULL,
    similarity_check_result TEXT NOT NULL,
    latency_ms REAL NOT NULL,
    error_details TEXT,
    recorded_at TEXT NOT NULL
);
"""


class MediaMintDatabase:
    """Manages SQLite persistence for all MediaMint workflow records."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        parent = os.path.dirname(db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def upsert_brand_profile(
        self, brand_brief: dict[str, Any], voice_profile: dict[str, Any]
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO brand_profiles (brand_name, city, brief_json, voice_profile_json, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(brand_name) DO UPDATE SET
                    city=excluded.city,
                    brief_json=excluded.brief_json,
                    voice_profile_json=excluded.voice_profile_json,
                    updated_at=excluded.updated_at
                """,
                (
                    brand_brief["brand_name"],
                    brand_brief.get("city", "Kochi"),
                    json.dumps(brand_brief, ensure_ascii=False),
                    json.dumps(voice_profile, ensure_ascii=False),
                    utc_now(),
                ),
            )

    def upsert_sample_posts(self, sample_posts: list[dict[str, Any]]) -> None:
        now = utc_now()
        with self._connect() as conn:
            for sp in sample_posts:
                conn.execute(
                    """
                    INSERT INTO sample_posts (sample_id, publication, title, text, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(sample_id) DO UPDATE SET
                        publication=excluded.publication,
                        title=excluded.title,
                        text=excluded.text
                    """,
                    (sp["sample_id"], sp["publication"], sp["title"], sp["text"], now),
                )

    def save_content_evaluation(self, record: dict[str, Any], preserve_existing_approval: bool = True) -> None:
        """Persist content item, similarity checks, claim checks, rewrite history, and audit log."""
        now = utc_now()
        cid = record["piece_id"]
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT approval_status, disclosure, final_content FROM content_items WHERE content_id = ?",
                (cid,),
            ).fetchone()

            approval_status = record["human_approval_status"]
            final_content = record["final_copy"]
            disclosure = record["disclosure_text"]
            if preserve_existing_approval and existing and existing["approval_status"] in ("APPROVED", "REJECTED"):
                approval_status = existing["approval_status"]
                if approval_status == "APPROVED":
                    disclosure = record["approved_disclosure_text"]
                    final_content = record["approved_final_copy"]

            conn.execute(
                """
                INSERT INTO content_items (
                    content_id, topic, publication, content_type, tour_id, scheduled_date,
                    draft_text, brand_voice_status, claim_status, originality_status,
                    similarity_score, matched_source, rewrite_status, final_content,
                    disclosure, approval_status, provider_mode, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(content_id) DO UPDATE SET
                    topic=excluded.topic,
                    publication=excluded.publication,
                    content_type=excluded.content_type,
                    tour_id=excluded.tour_id,
                    scheduled_date=excluded.scheduled_date,
                    draft_text=excluded.draft_text,
                    brand_voice_status=excluded.brand_voice_status,
                    claim_status=excluded.claim_status,
                    originality_status=excluded.originality_status,
                    similarity_score=excluded.similarity_score,
                    matched_source=excluded.matched_source,
                    rewrite_status=excluded.rewrite_status,
                    final_content=excluded.final_content,
                    disclosure=excluded.disclosure,
                    approval_status=excluded.approval_status,
                    provider_mode=excluded.provider_mode,
                    updated_at=excluded.updated_at
                """,
                (
                    cid,
                    record.get("topic", "Custom Topic"),
                    record["publication"],
                    record.get("content_type", "Regional Travel Article"),
                    record.get("tour_id"),
                    record.get("scheduled_date", now[:10]),
                    record["original_text"],
                    record.get("brand_voice_status", "ALIGNED"),
                    record["after_claim_status"],
                    record["originality_status"],
                    float(record["after_similarity"]),
                    ";".join(record.get("matched_sources", [])),
                    "REWRITTEN" if record["rewritten"] else "NOT_REQUIRED",
                    final_content,
                    disclosure,
                    approval_status,
                    record.get("provider_mode", "OFFLINE_DEMO"),
                    now,
                    now,
                ),
            )

            # Clear prior per-piece check details before inserting latest audit snapshot
            conn.execute("DELETE FROM similarity_checks WHERE content_id = ?", (cid,))
            conn.execute("DELETE FROM claim_verifications WHERE content_id = ?", (cid,))
            for phase_key, sim_key, cont_key, lcs_key, risk_key in [
                ("BEFORE", "before_similarity", "before_5gram", "before_longest_words", "before_risk_level"),
                ("AFTER", "after_similarity", "after_5gram", "after_longest_words", "after_risk_level"),
            ]:
                conn.execute(
                    """
                    INSERT INTO similarity_checks (
                        content_id, phase, similarity_score, containment_5gram, longest_match_words,
                        risk_level, matched_source, matched_existing_text, flagged_spans_json,
                        reason_for_flagging, legal_notice, checked_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cid,
                        phase_key,
                        float(record[sim_key]),
                        float(record[cont_key]),
                        int(record[lcs_key]),
                        record[risk_key],
                        ";".join(record.get("matched_sources", [])) if phase_key == "BEFORE" else "",
                        record.get("matched_existing_text", "") if phase_key == "BEFORE" else "",
                        json.dumps(record.get("flagged_spans", []) if phase_key == "BEFORE" else []),
                        record.get("reason_for_flagging", "") if phase_key == "BEFORE" else "Post-rewrite check",
                        record.get("legal_notice", ""),
                        now,
                    ),
                )

            for chk in record.get("claim_checks", []):
                conn.execute(
                    """
                    INSERT INTO claim_verifications (
                        content_id, phase, claim_text, status, reason, evidence_reference, checked_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cid,
                        "FINAL",
                        chk["claim"],
                        chk["status"],
                        chk.get("reason", chk.get("expected", "")),
                        chk.get("evidence_reference", "brand_brief.json"),
                        now,
                    ),
                )

            if record["rewritten"]:
                conn.execute("DELETE FROM rewriting_history WHERE content_id = ?", (cid,))
                conn.execute(
                    """
                    INSERT INTO rewriting_history (
                        content_id, original_text, rewritten_text, change_summary,
                        before_similarity, after_similarity, provider_mode, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cid,
                        record["original_text"],
                        record["final_copy"],
                        record["change_summary"],
                        float(record["before_similarity"]),
                        float(record["after_similarity"]),
                        record.get("provider_mode", "OFFLINE_DEMO"),
                        now,
                    ),
                )

            conn.execute(
                """
                INSERT INTO audit_history (content_id, stage, action, status, actor, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    "STAGE_3_4",
                    "REWRITE_AND_VERIFY" if record["rewritten"] else "VERIFY",
                    record["after_claim_status"],
                    record.get("provider_mode", "OFFLINE_DEMO"),
                    f"sim {record['before_similarity']} -> {record['after_similarity']} | approval={approval_status}",
                    now,
                ),
            )

    def update_manager_decision(
        self,
        content_id: str,
        decision: str,
        manager_name: str,
        notes: str,
        pending_disclosure: str,
        approved_disclosure: str,
    ) -> dict[str, Any]:
        """Explicit HITL Stage 4 decision: APPROVE or REJECT with truthful disclosure update."""
        if decision not in ("APPROVED", "REJECTED"):
            raise ValueError("Decision must be APPROVED or REJECTED.")
        now = utc_now()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM content_items WHERE content_id = ?", (content_id,)
            ).fetchone()
            if not row:
                raise KeyError(f"Content ID '{content_id}' not found in SQLite.")

            if decision == "APPROVED" and (
                row["claim_status"] != "Correct" or row["originality_status"] != "PASS"
            ):
                raise ValueError(
                    f"Cannot approve {content_id}: claim_status={row['claim_status']}, "
                    f"originality_status={row['originality_status']}."
                )

            final_text = row["final_content"]
            new_disclosure = approved_disclosure if decision == "APPROVED" else pending_disclosure
            if decision == "APPROVED":
                if pending_disclosure in final_text:
                    final_text = final_text.replace(pending_disclosure, approved_disclosure)
                elif approved_disclosure not in final_text:
                    final_text = final_text.rstrip() + " " + approved_disclosure
            else:
                if approved_disclosure in final_text:
                    final_text = final_text.replace(approved_disclosure, pending_disclosure)

            conn.execute(
                """
                UPDATE content_items
                SET approval_status = ?, disclosure = ?, final_content = ?, updated_at = ?
                WHERE content_id = ?
                """,
                (decision, new_disclosure, final_text, now, content_id),
            )
            conn.execute(
                """
                INSERT INTO audit_history (content_id, stage, action, status, actor, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    content_id,
                    "STAGE_4_HITL",
                    f"MANAGER_{decision}",
                    decision,
                    manager_name or "MediaMint Editorial Manager",
                    notes or f"Manager {decision.lower()} piece for publication.",
                    now,
                ),
            )
            updated = conn.execute(
                "SELECT * FROM content_items WHERE content_id = ?", (content_id,)
            ).fetchone()
            return dict(updated)

    def save_test_cases(self, rows: list[dict[str, Any]]) -> None:
        now = utc_now()
        with self._connect() as conn:
            for r in rows:
                conn.execute(
                    """
                    INSERT INTO test_case_results (
                        case_id, category, publication, tour_id, input_text, expected_result,
                        actual_result, status, explanation, error_details, similarity_score, evaluated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(case_id) DO UPDATE SET
                        actual_result=excluded.actual_result,
                        status=excluded.status,
                        explanation=excluded.explanation,
                        error_details=excluded.error_details,
                        similarity_score=excluded.similarity_score,
                        evaluated_at=excluded.evaluated_at
                    """,
                    (
                        r["case_id"],
                        r["category"],
                        r["publication"],
                        r.get("tour_id"),
                        r["input"],
                        r["expected_result"],
                        r["actual_result"],
                        r["status"],
                        r["explanation"],
                        r["error_or_hallucination_details"],
                        float(r["similarity_score"]),
                        now,
                    ),
                )

    def save_reliability_runs(self, rows: list[dict[str, Any]], clear_scope: str | None = None) -> None:
        now = utc_now()
        with self._connect() as conn:
            if clear_scope:
                conn.execute("DELETE FROM reliability_runs WHERE run_scope = ?", (clear_scope,))
            for r in rows:
                conn.execute(
                    """
                    INSERT INTO reliability_runs (
                        run_number, run_scope, model_name, input_id, execution_status,
                        output_validity, claim_check_result, similarity_check_result,
                        latency_ms, error_details, recorded_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        int(r["run_number"]),
                        r["run_scope"],
                        r["model_name"],
                        r["input_id"],
                        r["execution_status"],
                        1 if r["output_validity"] else 0,
                        r["claim_check_results"],
                        r["similarity_check_results"],
                        float(r["latency_ms"]),
                        r.get("error_details", ""),
                        now,
                    ),
                )

    def list_content_calendar(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM content_items ORDER BY scheduled_date ASC, content_id ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def list_audit_history(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_history ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    def list_rewriting_history(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM rewriting_history ORDER BY id DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def list_test_cases(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM test_case_results ORDER BY case_id ASC").fetchall()
            return [dict(r) for r in rows]

    def list_reliability_runs(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM reliability_runs ORDER BY run_scope ASC, run_number ASC"
            ).fetchall()
            return [dict(r) for r in rows]
