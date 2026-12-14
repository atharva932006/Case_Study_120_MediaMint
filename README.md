# Case Study no. 120 — MediaMint (Variant E)

**Brand Content Generator with Originality and Disclosure Checks**  
**Course:** AI and Prompt Engineering (Semester II) — B.Tech CSE 2025–29, ITM Skills University  
**Variant E Parameters:** City: `Kochi` | Scale: `4 regional publications` | Input data: `fictional travel articles` | Business question: `Which pieces risk copying existing text?` | Special requirements: `Compare 2 free-tier AI tools, document usage limits, document similarity-check results, rewrite flagged text`

---

## Project Architecture & Files

- `PROJECT_AUDIT.md` — Phase 1 requirement-by-requirement audit.
- `VIVA_PREPARATION.md` — Beginner-friendly explanations (20 concepts), 3–5 min presentation script, live demo script, and 22 Viva Q&As.
- `.env.example` / `.gitignore` — Environment template for `GEMINI_API_KEY` (never commit `.env` or API keys).
- `data/` — Approved synthetic Brand Brief (`SpiceCoast Journeys`), 3 sample posts, 4 regional publications, reference archive (`EXT-01..05`, `SLOGAN-01`), 20 content pieces, 30 synthetic test cases, `content_calendar.csv`, and SQLite database `mediamint.db`.
- `prompts/` — 5-prompt chain (`P1..P5`, `v1.3.0`) using all 6 building blocks, negative constraints, `[placeholders]`, and explicit input/output JSON contracts.
- `src/` — `llm_provider.py` (Google Gemini REST abstraction + `OFFLINE_DEMO` fallback), `database.py` (SQLite persistence), `similarity_engine.py`, `claim_verifier.py`, `rewriter_gate.py`, and `pipeline.py`.
- `app/demo_server.py` — Live SQLite-backed web studio (`http://127.0.0.1:8765`).
- `scripts/` — `run_evaluation.py`, `run_tool_comparison.py`, `generate_figures.py`, `build_report.py`.
- `docs/` & `figures/` — Problem Canvas, Mermaid + PNG 4-stage workflow, Tool Comparison, Responsible AI & Improvement log.
- `deliverables/Case_Study_120_MediaMint_Report.pdf` — Strictly 3-page submission report.

---

## Exact Run Commands

```bash
# 1. Optional: configure Google Gemini Free Tier API key (never commit .env)
cp Case_Study_120_MediaMint/.env.example Case_Study_120_MediaMint/.env
# Add GEMINI_API_KEY=... inside .env (or export GEMINI_API_KEY="..." in shell)

# 2. Run all 11 automated unit & integration tests
python3 "Case_Study_120_MediaMint/tests/test_pipeline.py"

# 3. Populate SQLite (data/mediamint.db) and export verified CSV results
python3 "Case_Study_120_MediaMint/scripts/run_evaluation.py"

# 4. Launch the live SQLite-backed Viva Demo UI (http://127.0.0.1:8765)
python3 "Case_Study_120_MediaMint/app/demo_server.py"

# 5. Optional: run live Google Gemini vs ChatGPT Free Tier comparison
python3 "Case_Study_120_MediaMint/scripts/run_tool_comparison.py" --mode print-prompt
python3 "Case_Study_120_MediaMint/scripts/run_tool_comparison.py" --mode interactive
# Or with GEMINI_API_KEY exported for 10 live Gemini runs:
python3 "Case_Study_120_MediaMint/scripts/run_tool_comparison.py" --mode gemini-api --runs 10

# 6. Regenerate figures and compile the 3-page PDF report
python3 "Case_Study_120_MediaMint/scripts/generate_figures.py"
python3 "Case_Study_120_MediaMint/scripts/build_report.py"
```

---

## AI-Use & Data Privacy Disclosure
All data in this repository is 100% synthetic (*SpiceCoast Journeys*). No passwords, API keys, or personal records are stored in the project. Target free-tier tools compared: **Google Gemini / AI Studio (Free Tier)** and **ChatGPT Free Tier (GPT-4o mini fallback)**. This project was built and verified with AI coding assistance (Antigravity / Gemini) and tested via `tests/test_pipeline.py` (11/11 passing) and `scripts/run_evaluation.py`.
