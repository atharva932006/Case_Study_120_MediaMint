# Prompt Chaining, Interface Contracts & Tool Comparison

## 1. Prompt Chain & Interface Contracts (`v1.3.0`)

Every stage passes a strict JSON payload validated by `validate_stage_contract()` in `src/rewriter_gate.py`. Failed JSON parsing, missing required fields, invalid types, API errors (`429`, timeouts, auth), or failed validation gates block progression—failed validations are never silently converted into passes.

| Step | Prompt ID | Required Fields | Optional Fields | Error & Gate Blocking Conditions | Next-Step Routing |
|---|---|---|---|---|---|
| **1** | `P1_AnalyzeBrandVoice` | `brand_name`, `tone_descriptors`, `mandatory_logistics`, `forbidden_cliches`, `evidence_summary` | `avg_sentence_words`, `recurring_vocabulary` | Missing sample post, empty `tone_descriptors`, or ungrounded logistics | Proceed to `P2` only on pass |
| **2** | `P2_DraftTravelArticle` | `publication`, `tour_id`, `headline`, `body`, `disclosure_included` | `word_count`, `claims_used`, `content_type` | Empty `body`, `disclosure_included != true`, invalid JSON, HTTP 429 / timeout | Proceed to `P3` only on pass |
| **3** | `P3_CheckClaimsAndOriginality` | `overall_score`, `claim_checks`, `disclosure_present`, `similarity_risk`, `rewrite_required` | `matched_sources`, `flagged_spans`, `human_escalation_required` | Invalid label, missing `claim_checks`, premature human-reviewed claim | `similarity_risk=true` $\rightarrow$ `P4`; `Wrong`/`Unverifiable` $\rightarrow$ Human Escalation; `Correct` + `PASS` $\rightarrow$ `P5` |
| **3b** | `P4_RewriteFlaggedText` | `rewritten_body`, `change_summary`, `disclosure_included` | `preserved_facts` | Empty rewrite, altered tour facts, or post-rewrite still flagged | Always re-enter `P3`; log to SQLite `rewriting_history` |
| **4** | `P5_FinalizeWithDisclosure` | `publication`, `tour_id`, `final_copy`, `similarity_score`, `claim_status`, `disclosure_verified`, `human_approval_status` | `manager_notes` | Attempted `APPROVED` on `Wrong`/`FLAGGED` content or invalid status | Starts `PENDING_MANAGER_REVIEW`; Manager Approve $\rightarrow$ `APPROVED` + human-reviewed disclosure |

---

## 2. Two Free-Tier AI Tool Comparison

**Confirmed Primary Provider:** Google Gemini / AI Studio (Free Tier)  
**Confirmed Secondary Comparison Tool:** ChatGPT Free Tier (GPT-4o mini fallback)

| Dimension | Google Gemini / AI Studio (Free Tier) | ChatGPT Free Tier (GPT-4o mini fallback) |
|---|---|---|
| **Official / Documented Usage Limits** | Project-level dynamic caps in AI Studio: Gemini Flash ~15–60 RPM, ~1M TPM, ~1,500 RPD; Gemini Pro ~2 RPM, ~32K TPM, 50 RPD (resets midnight PT; subject to dynamic adjustment). | Standard text messaging unlimited under fair-use safeguards; rolling 3–5 hour usage cap on flagship models before falling back to GPT-4o mini; separate stricter caps on file uploads, images, and tools. *(Exact rolling message counts vary dynamically and are not published as static integers.)* |
| **Context Window** | **1M–2M tokens** (holds full Brand Brief, 4 publication guides, 3 sample posts, and reference archive in one prompt). | **128k native API context** for GPT-4o mini (effective web session history constrained by product configuration). |
| **Accuracy & JSON Schema Control** | Supports native `responseMimeType: "application/json"` via Gemini REST API (`src/llm_provider.py`), improving JSON contract adherence. | High prose quality, but free web UI relies on prompt-level JSON formatting without API schema flags. |
| **Response Speed & Cost** | **\$0** on Free Tier; programmatic REST latency measured per call when `GEMINI_API_KEY` is exported. | **\$0** on ChatGPT web interface (OpenAI API has no ongoing free tier); manual copy-paste slows batch throughput. |
| **Privacy & Data Retention** | Free-tier AI Studio/API prompts and outputs **may be reviewed by human annotators and used to improve Google products**; paid billing tier required for confidentiality. | Default **trains on free-tier personal chats**; opt out via *Settings $\rightarrow$ Data controls $\rightarrow$ "Improve the model for everyone" OFF* or **Temporary Chat**. |
| **Integration** | Native REST API (`GeminiProvider` in `src/llm_provider.py`), automating `P1 -> P5` and 10-run tests. | Web UI only on free tier; cannot automate 20-piece batches or 10-run loops without paid API credits. |
| **Live Test Status (Same Inputs)** | **PENDING LIVE KEY EXECUTION** — Offline sandbox has no `GEMINI_API_KEY`; run `scripts/run_tool_comparison.py --mode gemini-api` to record date, exact model ID, RTT latency, JSON validity, and representative output. | **PENDING MANUAL WEB RUN** — Run `scripts/run_tool_comparison.py --mode interactive` using identical `P2` prompt in ChatGPT Temporary Chat to record date, model, latency, and representative output. |

### Final Tool Selection Justification
**Google Gemini / AI Studio (Free Tier)** is selected as MediaMint's primary prototyping provider because its native JSON mode, REST API (`src/llm_provider.py`), and 1M+ token context window integrate directly with the SQLite-backed `P1 -> P5` pipeline and validation gates at zero prototyping cost. Strictly synthetic data is used on free tiers, with upgrade to a confidential paid tier mandatory before onboarding real client briefs.
