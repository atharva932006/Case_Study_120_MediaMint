# Viva Preparation Guide — MediaMint Case Study No. 120 (Variant E)

This guide explains every part of our project in simple, clear language matching the actual files and code in `Case_Study_120_MediaMint/`.

---

## 1. Core Concepts Explained Simply (20 Topics)

1. **What is MediaMint?**  
   MediaMint is a fictional marketing and media agency based in **Kochi**. In **Variant E**, the agency produces fictional travel articles across **4 regional publications** (*Malabar Wanderer*, *Kochi Harbour Gazette*, *Deccan Coastlines*, and *Travancore Dispatch*) for our fictional client brand **SpiceCoast Journeys**.

2. **What problem does it solve?**  
   When marketing teams write many posts quickly, brand tone becomes inconsistent, factual details (like ticket prices or group size) can be wrong, drafts may accidentally copy existing articles or competitor slogans, and AI assistance might not be disclosed properly. Our workflow automates brand-voice checks, fact verification, similarity detection, rewriting, and truthful AI disclosure before a human manager approves publication.

3. **Why is prompt engineering needed?**  
   Asking an AI *"write a travel post"* gives generic brochure language (like *"hidden gem"*), wrong prices, or missing disclosures. Structured prompt engineering forces the AI to follow the exact brand voice, cite only verified numbers, avoid copied phrases, and output machine-readable JSON.

4. **What are the six prompt-building blocks?**  
   Every prompt in `prompts/prompt_library.md` has:
   - **Role** (who the AI acts as, e.g., Kochi Travel Copywriter)
   - **Context** (Brand Brief, sample posts, publication format)
   - **Task** (exact work to perform)
   - **Constraints** (rules + **negative constraints** like *"NEVER copy 5+ consecutive words"* or *"NEVER invent discounts"*)
   - **Examples** (few-shot sample input and expected JSON output)
   - **Format** (strict JSON schema)

5. **Why did we use Google Gemini?**  
   Google Gemini (via AI Studio / Gemini API free tier) offers a very large context window (1M–2M tokens), native JSON output mode (`responseMimeType: "application/json"`), and a free-tier REST API that integrates cleanly into our Python `GeminiProvider` (`src/llm_provider.py`). We also compare it with ChatGPT Free Tier in `docs/chaining_and_tool_comparison.md`.

6. **Why did we use SQLite?**  
   SQLite (`src/database.py`, stored in `data/mediamint.db`) is built right into Python (`sqlite3`) with zero server setup. It permanently saves brand profiles, sample posts, generated articles, similarity checks, claim verifications, rewriting history, the content calendar, test results, reliability runs, and manager approve/reject decisions even after you restart the app.

7. **What are the five prompts (`P1`–`P5`)?**  
   - **P1 (`P1_AnalyzeBrandVoice`):** Studies the 3 sample posts to extract tone, sentence length, vocabulary, and clichés to avoid.  
   - **P2 (`P2_DraftTravelArticle`):** Generates an article for one of the 4 regional publications in that voice.  
   - **P3 (`P3_CheckClaimsAndOriginality`):** Checks facts against the Brand Brief and checks text overlap against existing articles/slogans.  
   - **P4 (`P4_RewriteFlaggedText`):** Rewrites any flagged passage with fresh wording while keeping verified facts intact.  
   - **P5 (`P5_FinalizeWithDisclosure`):** Prepares the final packet for manager approval and updates the AI disclosure truthfully.

8. **How does the four-stage workflow work?**  
   - **Stage 1:** Brand Brief + 3 sample posts $\rightarrow$ Brand Voice Analysis (`P1`).  
   - **Stage 2:** Topic + publication + voice $\rightarrow$ Content Generation (`P2`).  
   - **Stage 3:** Fact verification, similarity/licence checks (`P3`), and rewriting if flagged (`P4`), then re-checking.  
   - **Stage 4:** Human Manager Approval (HITL) $\rightarrow$ Truthful Human-Reviewed AI Disclosure (`P5`) $\rightarrow$ Final Published Calendar.

9. **What is similarity checking?**  
   In `src/similarity_engine.py`, we strip the standard disclosure footer, mask official tour names and numeric logistics (`__ent__` boundaries so two articles about the same tour aren't penalized for sharing `"Fort Kochi Dawn Heritage Walk"` or `"₹1,200"`), and measure **5-gram overlap**, **3-gram Jaccard**, **stopword-filtered cosine similarity**, **longest common word sequence**, and **protected slogans** against `existing_corpus.json`, `sample_posts.json`, and all 20 regional pieces. Importantly, a similarity score is an editorial flag for review—it does **not** by itself prove plagiarism or copyright infringement.

10. **How does the rewriting mechanism work?**  
    When Stage 3 flags a piece (like `PC-03` matching `EXT-04`), `src/rewriter_gate.py` (`P4`) replaces the overlapping passages with completely fresh sentence structures and local Kochi imagery (via Gemini when configured, or curated/structural local rewrites offline), keeps exact prices/durations/caps unchanged, and **always loops back to Stage 3** to verify that similarity dropped safely and claims remain `Correct`. Both before and after versions are saved in SQLite `rewriting_history`.

11. **What is claim verification?**  
    In `src/claim_verifier.py`, every factual claim (price in `₹`, duration in hours, guest capacity, banned awards/discounts, community revenue share `80%`, and external rankings/surveys) is checked against `data/brand_brief.json` and labeled: **`Correct`**, **`Partly correct`**, **`Wrong`**, or **`Unverifiable`**—with a reason and evidence reference. Crucially, the Brand Brief is never treated as proof of external rankings or surveys.

12. **What is JSON?**  
    JSON (JavaScript Object Notation) is a structured key-value text format (`{"key": "value"}`). Instead of letting the AI reply with messy paragraphs, JSON lets our Python code automatically read `headline`, `body`, `overall_score`, and `similarity_risk` reliably.

13. **What is a prompt chain?**  
    Breaking one huge task into smaller specialized prompts (`P1 -> P2 -> P3 -> P4 -> P5`) where the JSON output of one step becomes the verified input of the next step.

14. **What is a validation gate?**  
    A checkpoint in Python (`validate_stage_contract` in `src/rewriter_gate.py`) between stages. If JSON is invalid, required fields are missing, similarity is too high, or claims are `Wrong`, the gate blocks the pipeline from continuing.

15. **Why is human approval required?**  
    We use a **Human-in-the-Loop (HITL)** model. AI cannot understand subtle cultural context, legal copyright nuance, or real-world accountability. So our Stage 4 SQLite gate locks every piece as `PENDING_MANAGER_REVIEW` until a human editorial manager clicks **Approve** (and blocks approval if a piece is still `Wrong` or `FLAGGED`).

16. **What is AI disclosure?**  
    A transparent notice telling readers AI helped write the draft. To remain **truthful**, unapproved drafts say *"AI-assisted draft: Generated with AI assistance; pending human editorial review."* Only after the manager actually clicks **Approve** in Stage 4 does it update to *"AI-assisted content: This draft was generated with AI assistance and reviewed by a human editor."*

17. **How were 30 test cases evaluated?**  
    `data/test_cases_30.json` contains 30 synthetic test drafts across 4 categories: `10 Correct`, `12 Wrong` (wrong prices, wrong guest caps, banned claims, copied texts/slogans), `4 Partly correct` (missing disclosure, missing logistics, clichés), and `4 Unverifiable` (external awards, surveys, municipal ferry schedules). `run_evaluation.py` runs `P3` on all 30 independently and saves the results in `results/audit_table_30.csv` and SQLite (`30/30` expected-label match).

18. **What is the ten-run reliability test?**  
    Running the same main prompt 10 times on the same input to check whether JSON stays valid, facts remain accurate, and outputs stay consistent across runs (`results/reliability_10_runs.csv`). When `GEMINI_API_KEY` is configured, `run_10_reliability_checks()` calls live Gemini 10 times; offline without a key, it runs 10 deterministic local-gate checks and explicitly labels live LLM testing as pending an API key.

19. **What are the limitations?**  
    - Local similarity checking compares English text against our curated reference archive and regional dataset, not the entire live internet.  
    - Without `GEMINI_API_KEY` exported, Stage 2/3D generation falls back to a clearly labeled offline demonstration mode.  
    - Malayalam-script copy and external live news claims still require human editorial checking.

20. **What would we improve in the future?**  
    Add embedding-based semantic similarity alongside n-gram matching, support Malayalam bilingual checking, connect a live web search verifier for external claims, and upgrade from the free Gemini tier to a non-training enterprise API tier before handling real agency client briefs.

---

## 2. 3–5 Minute Presentation Script

> "Good morning/afternoon. Today I am presenting **Case Study 120: MediaMint**, Variant E—a brand content generator with originality and disclosure checks designed for a Kochi marketing agency publishing fictional travel articles across four regional publications.
>
> **The Problem:** High-volume copywriting across multiple publications leads to inconsistent brand voice, accidental factual mistakes like wrong tour prices or guest limits, risk of copying existing travel articles or slogans, and missing AI disclosures.
>
> **Our 4-Stage Architecture:** First, **Stage 1 (`P1`)** analyzes three approved sample posts of our fictional brand *SpiceCoast Journeys* to build a validated JSON voice profile. Second, **Stage 2 (`P2`)** generates publication-specific drafts using a 6-block prompt with negative constraints and JSON contracts, powered by our `GeminiProvider` abstraction and backed by **SQLite** (`data/mediamint.db`).
>
> **Stage 3 (`P3` & `P4`)** is the core safety gate: it verifies every price, duration, guest cap, and banned claim against the Brand Brief—labeling outputs as `Correct`, `Partly correct`, `Wrong`, or `Unverifiable`—and runs our deterministic `similarity_engine.py` across the existing archive, sample posts, and all 20 regional pieces. Across our 20-piece dataset, **6 pieces (`PC-03, PC-05, PC-07, PC-11, PC-14, PC-19`)** were flagged for copying existing text or slogans, answering our business question. Each flagged piece goes through **`P4` rewriting** and is re-audited, dropping similarity scores from `0.85–1.00` down to `0.04–0.16`.
>
> **Stage 4 (`P5`) & HITL:** No piece can auto-publish. Every item starts with a truthful *pending-review* AI disclosure and waits in SQLite for a human manager to **Approve** or **Reject**, which updates the disclosure to *reviewed by a human editor* only after actual human sign-off.
>
> Finally, we validated the system on **30 synthetic test cases** (`30/30` agreement across all 4 labels), wrote an automated unit/integration test suite (`10/10` tests passing), compared Google Gemini free tier vs. ChatGPT free tier, and packaged everything into a live SQLite web demo. Thank you—I will now show the live demo."

---

## 3. Step-by-Step Live Demo Script (Viva)

1. **Start the server:**
   ```bash
   python3 Case_Study_120_MediaMint/app/demo_server.py
   ```
   Open `http://127.0.0.1:8765` in your browser.
2. **Show Tab 6 (Brand Profile & 3 Samples):** Point out *SpiceCoast Journeys* facts (`TOUR-01` to `TOUR-04`, banned claims) and the 3 approved sample posts.
3. **Show Tab 1 (Pre-loaded `PC-03` Flagged Example):**
   - Show the **highlighted matching text** (`<mark>`) matching `EXT-04` (`30` words, similarity `1.0`).
   - Click **"Rewrite Flagged Text (P4) & Re-Verify"**.
   - Show the **side-by-side Before vs. After diff**, similarity dropping from `1.0 -> 0.1629`, and claim status `Correct`.
4. **Demonstrate Stage 4 HITL Approval:**
   - Click **"Approve & Apply Human-Reviewed Disclosure"** and point out how the disclosure text truthfully updates from *"pending human editorial review"* to *"reviewed by a human editor"* and updates SQLite.
5. **Show Approval Bypass Prevention / Error Handling:**
   - Click **"Load TC-11 (Wrong Price)"** (`₹850` instead of `₹1,200`) and run `P3` (`Wrong`). Click **Approve** to show the backend blocks approving a `Wrong` draft!
6. **Generate New Content (`P2`):**
   - Enter a fresh topic (e.g., `"Monsoon spice weighing in Mattancherry"`), pick a publication, click **"Generate Brand-Style Content (P2)"** (shows `[GEMINI_LIVE]` if `GEMINI_API_KEY` is exported, or `[OFFLINE_DEMO]` clearly labeled if offline).
7. **Walk through Tabs 2–5:** Show the **SQLite Content Calendar**, **30-Case Validation**, **10-Run Reliability**, **Tool Comparison & Prompts**, and **Audit & Rewrite History**.

---

## 4. 22 Likely Viva Questions & Simple Answers

1. **Q: Why did you choose Variant E's business question?**  
   A: To ensure MediaMint doesn't publish text overlapping existing travel archives or competitor slogans; our engine flags `PC-03, PC-05, PC-07, PC-11, PC-14, PC-19` before approval.
2. **Q: Why do you strip the disclosure line before checking similarity?**  
   A: Because every article shares the same disclosure sentence; keeping it in would inflate similarity scores artificially across unrelated pieces.
3. **Q: Why did you use `__ent__` masking in `similarity_engine.py`?**  
   A: Two valid articles about the same tour *must* repeat official names like `"Fort Kochi Dawn Heritage Walk"` and `"₹1,200"`. Masking official entities with `__ent__` prevents false plagiarism flags on factual consistency while still catching copied prose.
4. **Q: Does a low similarity score guarantee there is no copyright problem?**  
   A: No. Our code explicitly includes a legal notice stating that similarity scores only flag lexical overlap for editorial review against our local corpus and do not prove or disprove legal infringement.
5. **Q: Why separate `pending_disclosure_line` from `approved_disclosure_line`?**  
   A: To stay truthful—an AI draft must not claim it was *"reviewed by a human editor"* until the human manager actually clicks Approve in Stage 4.
6. **Q: What happens if someone tries to approve a `Wrong` or `FLAGGED` article?**  
   A: `MediaMintDatabase.update_manager_decision()` raises a `ValueError` and the `/api/approve` endpoint returns HTTP 400, blocking the bypass.
7. **Q: What happens if Gemini returns invalid JSON or hits HTTP 429 rate limits?**  
   A: `GeminiProvider.generate_json()` catches `HTTPError(429)` and `JSONDecodeError`, raises a structured `ProviderError` (`RATE_LIMIT` / `INVALID_JSON`), and stops the stage instead of faking success.
8. **Q: Why not use a single big prompt instead of `P1 -> P5`?**  
   A: Single prompts mix drafting and self-grading, leading to missed errors. Chaining isolates voice extraction, drafting, independent verification, targeted rewriting, and human sign-off behind strict JSON gates.
9. **Q: How do you test prompt reliability?**  
   A: By running the same prompt 10 times (`run_10_reliability_checks`) and measuring JSON validity, execution success, claim checks, similarity checks, and latency.
10. **Q: What is the difference between `Wrong` and `Unverifiable` in your 30 test cases?**  
    A: `Wrong` contradicts the Brand Brief (like `₹850` vs `₹1,200`) or uses banned claims (`UNESCO award`) or copies text; `Unverifiable` makes external claims (`Top Experience 2026`, `14.3% mangrove growth`) that are neither proven nor disproven by the Brand Brief.
11. **Q: Can the Brand Brief prove an external ranking or survey statistic?**  
    A: No. `claim_verifier.py` never treats the internal Brand Brief as proof of third-party surveys, rankings, or municipal ferry schedules.
12. **Q: Why did you choose Google Gemini over ChatGPT Free Tier as the primary provider?**  
    A: Gemini Free Tier provides a REST API with native JSON mode and a 1M–2M token context window for automating `P1 -> P5`, whereas ChatGPT's free tier is web-only without free API automation.
13. **Q: Are there privacy risks with free-tier AI tools?**  
    A: Yes. Both Google AI Studio free tier and ChatGPT free tier may review or train on prompts by default, so we use strictly synthetic data and zero API keys in Git, and recommend upgrading to a confidential tier for real clients.
14. **Q: What did you change in Iteration 1 vs. Iteration 2 of your prompts?**  
    A: Iteration 1 added the 6 building blocks, JSON schemas, and negative constraints; Iteration 2 separated `P3` and `P4` rewriting and added entity boundary masking. Each changed one variable at a time.
15. **Q: How does `rewriter_gate.py` avoid shallow synonym swapping?**  
    A: `P4` explicitly prohibits shallow word swaps and instructs structural rewriting of sentence openings and verbs, followed by mandatory re-checking through `P3` to verify 5-gram and LCS overlap dropped.
16. **Q: Why SQLite instead of just CSV files?**  
    A: SQLite supports atomic transactions, relational tables (`content_items`, `similarity_checks`, `claim_verifications`, `rewriting_history`, `audit_history`), and enforces state rules like blocking invalid approvals.
17. **Q: How would you modify a prompt live if asked during the viva?**  
    A: Edit `prompts/prompt_templates.json` or `build_p2_prompt()` in `src/pipeline.py` (e.g., adding a new negative constraint or changing target word counts) and re-run `tests/test_pipeline.py` or `/api/generate` in the live UI.
18. **Q: Which pieces are persisted in `content_calendar.csv`?**  
    A: All 20 pieces (`PC-01` to `PC-20`) across the 4 regional publications, synced directly from SQLite (`content_items`).
19. **Q: What does the `"human-in-the-loop"` oversight model mean here?**  
    A: The AI assists with drafting and automated screening, but a human editorial manager remains directly in the approval path before any piece can be marked `APPROVED`.
20. **Q: What happens if you run the app without `GEMINI_API_KEY`?**  
    A: `get_provider()` returns `OfflineDemoProvider` and labels every screen and database row as `OFFLINE_DEMO` so nobody mistakes local demo composition for live Gemini API output.
21. **Q: How did you verify the code works?**  
    A: By running `tests/test_pipeline.py` (10 unit & integration tests covering contracts, similarity, claims, SQLite, approval bypass, and mocked HTTP 429/JSON errors) and `scripts/run_evaluation.py`.
22. **Q: What is your final Go / No-Go recommendation for MediaMint?**  
    A: **Conditional Go**: safe to pilot with automated `P3/P4` gates, mandatory HITL manager approval, and a paid/confidential API tier before real client data is used.
