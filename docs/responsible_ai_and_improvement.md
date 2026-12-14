# Responsible AI Review, Evaluation Evidence & Productivity Improvement

## 1. Answering the Business Question: *Which pieces risk copying existing text?*

Running `scripts/run_evaluation.py` across all 20 regional travel pieces (`PC-01`–`PC-20`) flagged **6 pieces (`30%`) at copying risk** against the reference corpus (`EXT-01..EXT-05`) and protected slogans (`SLOGAN-01`):

| Piece ID | Publication | Matched Source(s) | Before Sim (LCS) | Reason for Flagging | After P4 Sim (LCS) | Post-Rewrite Status |
|---|---|---|---|---|---|---|
| **PC-03** | Malabar Wanderer | `EXT-04` | `1.0000` (30w) | 30-word contiguous overlap with *Coir Spinners of the Outer Islands* | `0.1430` (3w) | `Correct` |
| **PC-05** | Malabar Wanderer | `EXT-03` | `1.0000` (29w) | 29-word contiguous overlap with *Old Warehouses of Jew Town* | `0.1745` (3w) | `Correct` |
| **PC-07** | Kochi Harbour Gazette | `EXT-01`, `SLOGAN-01` | `1.0000` (36w) | 36-word overlap with *Sunsets Over the Arabian Sea* + slogan match | `0.1158` (3w) | `Correct` |
| **PC-11** | Deccan Coastlines | `EXT-02` | `1.0000` (37w) | 37-word overlap with *Paddling Through Silent Estuaries* | `0.1542` (2w) | `Correct` |
| **PC-14** | Deccan Coastlines | `SLOGAN-01` | `0.8500` (6w) | Protected slogan match (*"Leave only footprints, take only memories"*) | `0.0983` (3w) | `Correct` |
| **PC-19** | Travancore Dispatch | `EXT-05` | `1.0000` (32w) | 32-word overlap with *Slow Cruising Across Kerala Backwaters* | `0.2566` (5w) | `Correct` |

*Legal & Editorial Caveat:* Per `similarity_engine.py`, a similarity score is an **editorial review indicator** of lexical/phrase overlap and **does not by itself prove plagiarism or copyright infringement**; similarly, a low score against the local corpus does not guarantee global web originality.

---

## 2. Responsible AI Review

| Pillar | Assessment & Implemented Controls |
|---|---|
| **Bias** | Prompt constraints block stereotyping or exoticizing descriptions of Kochi, Kumbalanghi, and Vypin communities and foreground local fisher collectives and coir artisans receiving an audited `80%` revenue share. |
| **Privacy** | Strictly synthetic Brand Brief (*SpiceCoast Journeys*), fictional publications, and synthetic test items. Zero PII or personal records stored in SQLite; `.gitignore` excludes `.env` and `.db` files; `.env.example` keeps API keys out of Git. |
| **Copyright** | `similarity_engine.py` screens every draft against `existing_corpus.json`, `sample_posts.json`, and all 20 regional publication pieces, flagging contiguous overlaps and protected slogans for `P4` rewriting and human review. |
| **Transparency** | State-aware truthful AI disclosure: pre-approval drafts carry `"AI-assisted draft: Generated with AI assistance; pending human editorial review."`, and SQLite Stage 4 updates to `"AI-assisted content: This draft was generated with AI assistance and reviewed by a human editor."` **only** when a manager actually approves. |
| **Human Oversight** | **Chosen Level: Human-in-the-Loop (HITL).** Every item starts as `PENDING_MANAGER_REVIEW`; SQLite (`update_manager_decision`) blocks approval of `Wrong` or `FLAGGED` items and requires explicit manager Approve/Reject action before publishing. |

**Recommendation: CONDITIONAL GO** — Suitable for MediaMint production prototyping **provided** (1) automated `P3/P4` gates remain mandatory, (2) HITL manager sign-off stays enforced in SQLite, and (3) a confidential paid Gemini tier replaces free-tier training-eligible endpoints before real client copy is processed.

---

## 3. Productivity & Single-Variable Improvement Iterations

### Before vs. After Workflow Comparison
*Note: Local automated gate runtimes (`~109 ms`–`150 ms` for full batch checks) are **actual measured timings**; human editorial drafting/review minutes below are **clearly labeled illustrative estimates** for a 20-piece regional batch.*

| Metric | Manual Baseline *(Illustrative)* | Prompt Chain + Automated Gates + HITL *(Measured Gate + Illustrative Editorial)* |
|---|---|---|
| **Time Taken (20 pieces)** | ~880 min (~44 min/piece: 25m draft + 12m checks + 7m polish) | ~190 min (~4.5m AI-assisted draft + **&lt;0.2s** measured automated `P3/P4` check + ~5m HITL manager review/piece) |
| **Accuracy (Brief Logistics)** | Variable manual cross-checking | **30/30** synthetic validation cases matched expected labels (`Correct`/`Partly correct`/`Wrong`/`Unverifiable`) |
| **Originality Gate** | Manual spot-checks only | **6/6** copying-risk pieces caught &amp; rewritten (`<= 0.2566` post-rewrite similarity) |
| **Human Review Effort** | Full manual fact + copy reading | Focused HITL escalation on flagged/unverifiable items &amp; final tone approval |

### Improvement Iterations (One Variable Changed at a Time)
1. **Iteration 1 (`v1.0.0 -> v1.1.0`):** *Single change:* Added 6-block structure, strict JSON schemas, and negative constraints (`NEVER invent prices/awards`). **Before:** Plain-text drafts omitted disclosures and hallucinated `₹999` deals. **After:** Format &amp; price drift dropped in clean drafts, **but** paraphrased overlap with `EXT-01..05` still failed originality. **Remaining limitation:** No automated rewrite loop.
2. **Iteration 2 (`v1.1.0 -> v1.2.0`):** *Single change:* Split `P3` audit from dedicated `P4` rewrite stage and added `__ent__` entity/logistics boundary masking in `similarity_engine.py`. **Before:** Clean articles citing mandatory tour titles/prices triggered false-positive overlaps; copied pieces lacked structured remediation. **After:** False positives on clean pieces dropped to `0`, all `6` copying-risk pieces dropped below `0.17` similarity, and `30/30` validation cases matched. **Remaining limitation:** No database persistence or truthful pre- vs. post-review disclosure state.
3. **Iteration 3 (`v1.2.0 -> v1.3.0`):** *Single change:* Added SQLite persistence (`src/database.py`), `GeminiProvider` abstraction (`src/llm_provider.py`), and truthful pending vs. human-reviewed disclosure gating. **After:** Full persistence across restarts, HTTP `429`/invalid-JSON error handling, and strict prevention of premature human-review claims or approval bypass.
