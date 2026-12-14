# MediaMint Prompt Library (Case Study 120 — Variant E)

**Agency:** MediaMint (Kochi)  
**Approved Brand:** SpiceCoast Journeys (Fort Kochi)  
**Publications (4):** *Malabar Wanderer*, *Kochi Harbour Gazette*, *Deccan Coastlines*, *Travancore Dispatch*  
**Library Version:** `v1.3.0`

Every prompt implements the **6 mandatory building blocks** (`Role`, `Context`, `Task`, `Constraints` with negative constraints, `Examples`, and `Format`), reusable `[placeholders]`, strict JSON contracts (`input_schema`, `output_schema`, `required_fields`, `optional_fields`, `validation_rules`, `error_conditions`, `next_step_conditions`), and **truthful pre-review vs. post-review AI disclosure**.

---

## Prompt Version History

| Version | Single Variable Changed | Observed Impact |
|---|---|---|
| **v1.0.0** | Baseline single-shot prompt (plain text, no negative constraints) | Frequent style drift, omitted disclosures, and fabricated discounts/awards. |
| **v1.1.0** | Added 6-block structure, JSON schemas, and negative constraints (`NEVER invent...`) | Eliminated formatting breaks and banned-claim drift, but paraphrased overlap with reference texts still failed originality. |
| **v1.2.0** | Added `P3` + `P4` rewrite loop and official-entity masking in `similarity_engine.py` | Caught and rewrote all `6` copying-risk pieces below threshold; `0` false positives on clean drafts. |
| **v1.3.0** | Added explicit per-stage interface contracts, truthful state-aware disclosure (`pending` vs `reviewed by a human editor`), and SQLite HITL gating | Prevented unapproved drafts from claiming human review; persisted full audit & rewrite history in SQLite. |

---

## P1 — `P1_AnalyzeBrandVoice` (v1.3.0)

- **Role:** Senior Brand Strategist at MediaMint in `[CITY]` calibrating brand voice for `[TARGET_AUDIENCE]`.
- **Context:** Content objectives: `[CONTENT_OBJECTIVES]`. Approved exemplars for `[BRAND_NAME]`: `[SAMPLE_POST_1]`, `[SAMPLE_POST_2]`, `[SAMPLE_POST_3]`.
- **Task:** Analyze tone, vocabulary, sentence length/structure, sensory openings, recurring logistics, and prohibited phrases across the 3 samples.
- **Constraints:** Ground every rule strictly in observable patterns from the 3 samples. **Negative Constraints:** NEVER invent brand history/awards/slogans absent from samples; NEVER recommend clichés in `[BANNED_PHRASES_LIST]`.
- **Examples:** Input: 3 SpiceCoast sample posts $\rightarrow$ Output JSON with `tone_descriptors: ["warm", "observant", "unhurried", "locally grounded"]`, `sentence_length_range: [13, 29]`, `mandatory_logistics: ["duration_hours", "max_guests", "price_inr"]`, and `evidence_summary`.
- **Format & Interface Contract:**
  - *Required Output Fields:* `brand_name`, `tone_descriptors`, `mandatory_logistics`, `forbidden_cliches`, `evidence_summary` (*Optional:* `avg_sentence_words`, `recurring_vocabulary`).
  - *Validation / Gate:* `tone_descriptors` non-empty and `evidence_summary` proves all 3 samples support `mandatory_logistics`.
  - *Error Handling:* Reject missing sample posts, invalid JSON, or ungrounded rules. *Next Step:* Proceed to `P2` only on pass.

---

## P2 — `P2_DraftTravelArticle` (v1.3.0)

- **Role:** Kochi-based Travel Copywriter at MediaMint writing a `[CONTENT_TYPE]` for `[PUBLICATION]` reaching `[AUDIENCE]`.
- **Context:** Brand `[BRAND_NAME]`, voice `[VOICE_PROFILE_JSON]`, verified tour `[VERIFIED_TOUR_JSON]`, topic `[TOPIC]`.
- **Task:** Draft `[TARGET_WORD_MIN]`–`[TARGET_WORD_MAX]` words opening with a grounded coastal detail, citing exact logistics, and ending verbatim with `[PENDING_DISCLOSURE_LINE]`.
- **Constraints:** Cite exact `duration_hours`, `max_guests`, `price_inr`. **Negative Constraints:** NEVER copy $\ge 5$ consecutive words from sample posts, reference articles, or slogans; NEVER fabricate rankings, external surveys, or discounts; NEVER claim human editorial review prior to Stage 4.
- **Examples:** Input: `Malabar Wanderer`, `TOUR-01`, `"Spice warehouses before dawn"` $\rightarrow$ JSON with `publication`, `tour_id`, `headline`, `body`, `word_count`, `claims_used`, `disclosure_included: true`.
- **Format & Interface Contract:**
  - *Required Output Fields:* `publication`, `tour_id`, `headline`, `body`, `disclosure_included` (*Optional:* `word_count`, `claims_used`, `content_type`).
  - *Validation / Gate:* Non-empty `body`, `disclosure_included == true`, no premature human-review wording.
  - *Error Handling:* Handle invalid JSON, missing fields, HTTP 429 rate limits, or timeouts via `ProviderError`. *Next Step:* Route to `P3` only on pass.

---

## P3 — `P3_CheckClaimsAndOriginality` (v1.3.0)

- **Role:** Editorial Fact-Checker & Originality Auditor at MediaMint.
- **Context:** Screen `[DRAFT_TEXT]` against `[BRAND_BRIEF_JSON]`, `[EXISTING_CORPUS_JSON]`, sample posts, and the 4 regional publication datasets (`[SIMILARITY_THRESHOLD]`).
- **Task:** Classify every factual claim (`Correct`, `Partly correct`, `Wrong`, `Unverifiable`) with `reason` + `evidence_reference`, check truthful disclosure, and detect overlapping passages/slogans.
- **Constraints:** **Negative Constraints:** NEVER treat the Brand Brief as proof of external rankings, surveys, or municipal schedules; NEVER claim a similarity score proves plagiarism or legal infringement; NEVER mark an unapproved draft claiming human review as `Correct`.
- **Examples:** Input: draft quoting `₹850` and sharing 30 words from `EXT-04` $\rightarrow$ Output `overall_score: "Wrong"`, `similarity_risk: true`, `matched_sources: ["EXT-04"]`, `rewrite_required: true`.
- **Format & Interface Contract:**
  - *Required Output Fields:* `overall_score`, `claim_checks`, `disclosure_present`, `similarity_risk`, `rewrite_required` (*Optional:* `matched_sources`, `flagged_spans`, `human_escalation_required`).
  - *Next Step:* If `similarity_risk == true` $\rightarrow$ route to `P4`. If `Wrong` or `Unverifiable` $\rightarrow$ block & escalate to human review. If `Correct` and `PASS` $\rightarrow$ route to Stage 4 (`P5`).

---

## P4 — `P4_RewriteFlaggedText` (v1.3.0 — Special Requirement)

- **Role:** Senior Copy Editor at MediaMint specializing in originality remediation.
- **Context:** `[FLAGGED_DRAFT]` overlapped with `[MATCHED_SOURCE_TEXT]` on spans `[FLAGGED_SPANS_JSON]`.
- **Task:** Structurally rewrite flagged passages with fresh Kochi imagery and active verbs while preserving `[VERIFIED_TOUR_JSON]` facts and ending verbatim with `[PENDING_DISCLOSURE_LINE]`.
- **Constraints:** Document all changes in `change_summary`. **Negative Constraints:** NEVER perform shallow synonym swaps; NEVER invent claims outside `[VERIFIED_TOUR_JSON]`.
- **Examples:** Input: `PC-03` (`EXT-04` overlap) $\rightarrow$ Output `rewritten_body`, `change_summary`, `disclosure_included: true`.
- **Format & Interface Contract:**
  - *Required Output Fields:* `rewritten_body`, `change_summary`, `disclosure_included` (*Optional:* `preserved_facts`).
  - *Next Step:* Always loop back to `P3` to re-verify similarity and claims; persist before/after record in SQLite `rewriting_history`.

---

## P5 — `P5_FinalizeWithDisclosure` (v1.3.0)

- **Role:** Publication Release Coordinator at MediaMint.
- **Context:** Verified copy `[VERIFIED_BODY]` for `[PUBLICATION]` (`[TOUR_ID]`) passed Stage 3 (`[CLAIM_STATUS]`, `[SIMILARITY_SCORE]`).
- **Task:** Lock packet in SQLite as `PENDING_MANAGER_REVIEW`; apply `[APPROVED_DISCLOSURE_LINE]` (*"AI-assisted content: This draft was generated with AI assistance and reviewed by a human editor."*) **only** upon explicit manager approval.
- **Constraints:** **Negative Constraints:** NEVER auto-approve without human action; NEVER insert human-reviewed disclosure before actual human approval.
- **Format & Interface Contract:**
  - *Required Output Fields:* `publication`, `tour_id`, `final_copy`, `similarity_score`, `claim_status`, `disclosure_verified`, `human_approval_status`.
  - *Next Step:* Manager approves $\rightarrow$ `APPROVED` + human-reviewed disclosure; Manager rejects $\rightarrow$ `REJECTED` + return to Stage 2/3.
