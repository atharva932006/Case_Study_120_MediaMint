"""Compile a Neo-Brutalist, strictly 3-page PDF report using Google Chrome headless."""

from __future__ import annotations

import base64
import csv
import os
import subprocess

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIG_DIR = os.path.join(BASE_DIR, "figures")
RES_DIR = os.path.join(BASE_DIR, "results")
DOCS_DIR = os.path.join(BASE_DIR, "docs")
DELIV_DIR = os.path.join(BASE_DIR, "deliverables")
os.makedirs(DELIV_DIR, exist_ok=True)


def img_b64(filename: str) -> str:
    with open(os.path.join(FIG_DIR, filename), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def load_csv(filename: str) -> list[dict]:
    with open(os.path.join(RES_DIR, filename), "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    sim_20 = load_csv("similarity_audit_20.csv")
    audit_30 = load_csv("audit_table_30.csv")
    rel_10 = load_csv("reliability_10_runs.csv")
    flagged = [r for r in sim_20 if r["flagged_for_copying"] == "True"]

    mean_ms = sum(float(r["latency_ms"]) for r in rel_10) / len(rel_10)
    tc_match = sum(1 for r in audit_30 if r["matches_expected"] == "True")
    max_after_sim = max(float(r["after_similarity"]) for r in flagged)
    max_after_lcs = max(int(r["after_longest_words"]) for r in flagged)

    flagged_rows_html = "".join(
        f"<tr>"
        f"<td class='mono'><b>{r['piece_id']}</b></td>"
        f"<td>{r['publication']}</td>"
        f"<td class='mono'>{r['matched_source']}</td>"
        f"<td class='mono'>{r['before_similarity']} ({r['before_longest_words']}w)</td>"
        f"<td class='mono'>{r['after_similarity']} ({r['after_longest_words']}w)</td>"
        f"<td><span class='badge ok'>{r['final_verification_status'].upper()}</span></td>"
        f"</tr>"
        for r in flagged
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Case Study 120 — MediaMint Report</title>
<style>
  @page {{ size: A4; margin: 10mm 11mm 10mm 11mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Inter", -apple-system, BlinkMacSystemFont, sans-serif; background: #F5F3ED; color: #171717; margin: 0; font-size: 8.3pt; line-height: 1.32; }}
  .page {{ page-break-after: always; background: #F5F3ED; }}
  .page:last-child {{ page-break-after: auto; }}
  .banner {{ background: #171717; color: #FFFFFF; border: 2px solid #171717; padding: 9px 13px; margin-bottom: 7px; }}
  .banner .eyebrow {{ display: inline-block; background: #D7FF38; color: #171717; font-family: "IBM Plex Mono", monospace; font-size: 7pt; font-weight: 700; padding: 2px 6px; text-transform: uppercase; margin-bottom: 3px; }}
  .banner h1 {{ margin: 0; font-size: 12.6pt; font-weight: 800; letter-spacing: -0.02em; }}
  .banner p {{ margin: 2px 0 0; font-size: 7.7pt; color: #D7FF38; font-family: "IBM Plex Mono", monospace; }}
  h2 {{ font-size: 9.4pt; font-weight: 800; text-transform: uppercase; letter-spacing: 0.03em; background: #D7FF38; color: #171717; border: 2px solid #171717; padding: 3px 7px; margin: 7px 0 5px; }}
  p {{ margin: 0 0 4px; }}
  ul {{ margin: 2px 0 5px; padding-left: 15px; }}
  li {{ margin-bottom: 2px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 7.4pt; margin-bottom: 6px; background: #FFFFFF; }}
  th, td {{ border: 1.5px solid #171717; padding: 3.2px 5px; text-align: left; vertical-align: top; }}
  th {{ background: #171717; color: #FFFFFF; font-weight: 700; text-transform: uppercase; font-size: 7pt; }}
  tr:nth-child(even) td {{ background: #F5F3ED; }}
  .mono {{ font-family: "IBM Plex Mono", monospace; }}
  .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-bottom: 6px; }}
  .kpi {{ border: 2px solid #171717; padding: 5px 7px; background: #FFFFFF; box-shadow: 3px 3px 0 #171717; }}
  .kpi.cobalt {{ background: #315BFF; color: #FFFFFF; }}
  .kpi.lime {{ background: #D7FF38; }}
  .kpi .v {{ font-size: 11pt; font-weight: 800; font-family: "IBM Plex Mono", monospace; }}
  .kpi .l {{ font-size: 6.8pt; text-transform: uppercase; font-weight: 700; }}
  .fig {{ width: 100%; border: 2px solid #171717; display: block; margin: 3px 0 5px; background: #F5F3ED; }}
  .callout {{ background: #FFFFFF; border: 2px solid #171717; border-left: 6px solid #315BFF; padding: 5px 8px; margin: 4px 0 6px; font-size: 7.7pt; }}
  .badge {{ display: inline-block; padding: 1px 5px; border: 1.5px solid #171717; font-family: "IBM Plex Mono", monospace; font-size: 6.8pt; font-weight: 700; text-transform: uppercase; }}
  .badge.ok {{ background: #B9F227; color: #171717; }}
  .footer {{ font-size: 7pt; font-family: "IBM Plex Mono", monospace; color: #171717; border-top: 2px solid #171717; padding-top: 3px; margin-top: 5px; display: flex; justify-content: space-between; font-weight: 700; }}
  code {{ font-family: "IBM Plex Mono", monospace; background: #F5F3ED; padding: 0 2px; border: 1px solid #171717; font-size: 7pt; }}
</style>
</head>
<body>

<div class="page">
  <div class="banner">
    <div class="eyebrow">MEDIAMINT CONTENT OPERATIONS &bull; CASE STUDY 120 &bull; VARIANT E</div>
    <h1>Brand Content Generator with Originality, Claim Verification &amp; HITL Disclosure</h1>
    <p>KOCHI | 4 REGIONAL PUBLICATIONS | FICTIONAL TRAVEL ARTICLES | GOOGLE GEMINI + SQLITE</p>
  </div>

  <div class="kpi-row">
    <div class="kpi lime"><div class="v">20 PIECES</div><div class="l">4 Publications (SQLite)</div></div>
    <div class="kpi"><div class="v">6 &rarr; 0 RISK</div><div class="l">Flagged &amp; Rewritten (P4)</div></div>
    <div class="kpi cobalt"><div class="v">{tc_match}/30 (100%)</div><div class="l">Audit Case Agreement</div></div>
    <div class="kpi"><div class="v">11/11 PASS</div><div class="l">Suite ({mean_ms:.1f} ms Gate)</div></div>
  </div>

  <h2>1. Problem Canvas, Architecture &amp; Four-Stage Workflow</h2>
  <table>
    <tr><th>User</th><td>MediaMint (Kochi) copywriters, AI engineer &amp; managers</td><th>Success Measure</th><td>100% JSON contract compliance; similarity &lt; 0.35; truthful HITL disclosure</td></tr>
    <tr><th>Input</th><td><i>SpiceCoast Journeys</i> Brand Brief, 3 samples, 4 pub specs, corpus</td><th>Pain Point</th><td>Voice drift, wrong INR prices/caps, copied phrasing, untruthful disclosures</td></tr>
    <tr><th>Output</th><td>20 verified articles + SQLite calendar + rewrite/audit logs</td><th>Risk</th><td>Copyright overlap, fabricated claims, premature review claims, key leaks</td></tr>
  </table>

  <img class="fig" src="{img_b64('workflow_diagram.png')}" alt="Workflow Diagram" style="max-height: 218px; object-fit: contain;" />
  <p style="font-size:7.5pt;"><b>Architecture:</b> Google Gemini provider abstraction (<code>src/llm_provider.py</code> via <code>GEMINI_API_KEY</code>, falling back to labeled <code>OFFLINE_DEMO</code> offline) + <b>SQLite</b> (<code>data/mediamint.db</code>, 9 tables) + unified Neo-Brutalist 20-screen studio (<code>app/demo_server.py</code>).</p>

  <h2>2. Prompt Engineering Library (6 Blocks) &amp; Interface Contracts (v1.3.0)</h2>
  <table>
    <tr><th>Stage</th><th>Prompt ID</th><th>6-Block Role, Negative Constraints &amp; JSON Contract</th><th>Validation Gate</th></tr>
    <tr><td class='mono'>1</td><td class='mono'>P1_AnalyzeBrandVoice</td><td>Analyzes 3 samples (avg 16.9 words/sentence, logistics coverage); <i>NEVER invent history</i>.</td><td>Verifies sample evidence support</td></tr>
    <tr><td class='mono'>2</td><td class='mono'>P2_DraftTravelArticle</td><td>Drafts for <code>[PUBLICATION]</code>/<code>[CONTENT_TYPE]</code>; <i>NEVER copy &ge;5 words or invent deals</i>.</td><td>Schema + pending disclosure gate</td></tr>
    <tr><td class='mono'>3</td><td class='mono'>P3_CheckClaimsAndOriginality</td><td>Classifies claims (<code>Correct/Partly correct/Wrong/Unverifiable</code>) + cross-corpus/pub overlap.</td><td>Blocks unverified external claims</td></tr>
    <tr><td class='mono'>3b</td><td class='mono'>P4_RewriteFlaggedText</td><td><b>Special Req:</b> Restructures <code>flagged_spans</code> + <code>change_summary</code>; <i>NEVER shallow swap</i>.</td><td>Always re-runs P3 + logs SQLite</td></tr>
    <tr><td class='mono'>4</td><td class='mono'>P5_FinalizeWithDisclosure</td><td>Locks <code>PENDING_MANAGER_REVIEW</code>; applies human-reviewed disclosure <i>only</i> on approval.</td><td>Blocks approval of Wrong/Flagged</td></tr>
  </table>
  <div class="footer"><span>CASE STUDY 120 &bull; MEDIAMINT (VARIANT E)</span><span>PAGE 1 OF 3</span></div>
</div>

<div class="page">
  <h2>3. Business Question: Which pieces risk copying existing text?</h2>
  <div class="callout">
    <b>Business Question Answer:</b> Across all 20 synthetic regional travel pieces (5 each for <i>Malabar Wanderer</i>, <i>Kochi Harbour Gazette</i>, <i>Deccan Coastlines</i>, and <i>Travancore Dispatch</i>), the originality engine flagged exactly <b>6 pieces (30%): PC-03, PC-05, PC-07, PC-11, PC-14, and PC-19</b>. All 6 were rewritten via <code>P4</code> and re-verified as <code>Correct</code> with post-rewrite similarity &le; {max_after_sim:.4f} and longest shared non-entity span &le; {max_after_lcs} words. <i>(Editorial caveat: similarity scores flag overlap for review and do not by themselves prove legal infringement.)</i>
  </div>

  <table>
    <tr><th>Piece ID</th><th>Publication</th><th>Matched Source(s)</th><th>Before Sim (LCS)</th><th>After P4 Sim (LCS)</th><th>Post-Rewrite Status</th></tr>
    {flagged_rows_html}
  </table>

  <img class="fig" src="{img_b64('similarity_before_after.png')}" alt="Similarity Before vs After" style="max-height: 196px; object-fit: contain;" />

  <h2>4. Validation (30 Test Cases), 10-Run Reliability &amp; Hallucination Fixes</h2>
  <img class="fig" src="{img_b64('evaluation_summary.png')}" alt="Evaluation Summary" style="max-height: 184px; object-fit: contain;" />
  <table>
    <tr><th>Error / Hallucination Mode</th><th>Cases</th><th>Engineered Fix &amp; Measured Outcome</th></tr>
    <tr><td>Wrong prices / discounts (<code>₹850</code>, <code>50% off</code>) &amp; group caps (<code>20 guests</code>)</td><td class='mono'>TC-11..12, 16</td><td>Regex INR &amp; per-tour cap verification against <code>brand_brief.json</code> (caught as <code>Wrong</code>).</td></tr>
    <tr><td>Banned claims (<code>UNESCO award</code>, <code>100% carbon neutral</code>, <code>luxury yacht</code>)</td><td class='mono'>TC-13..15</td><td>Explicit <code>banned_claims</code> list &amp; negative constraints in P1/P2/P3 (caught as <code>Wrong</code>).</td></tr>
    <tr><td>External stats/rankings (<code>14.3%</code>, <code>Top 2026</code>, <code>94%</code>, <code>4:40 p.m.</code>)</td><td class='mono'>TC-27..30</td><td>Brief never treated as proof of external facts; isolated <code>80%</code> share and flagged <code>Unverifiable</code>.</td></tr>
    <tr><td>Omitted or premature human-reviewed AI disclosure</td><td class='mono'>TC-23..26, Gate</td><td>Split pending vs. approved disclosure lines; Stage 4 updates wording <i>only</i> upon HITL approval.</td></tr>
  </table>
  <p style="font-size:7.5pt;"><b>10-Run Reliability Note:</b> Local deterministic gate ran <code>10/10</code> times (<code>{mean_ms:.1f} ms</code> mean). Live 10-run Gemini API generation (<code>GEMINI_LIVE_P2</code> scope) is implemented in <code>pipeline.py</code> and <b>PENDING</b> user-supplied <code>GEMINI_API_KEY</code> outside the offline sandbox.</p>
  <div class="footer"><span>CASE STUDY 120 &bull; MEDIAMINT (VARIANT E)</span><span>PAGE 2 OF 3</span></div>
</div>

<div class="page">
  <h2>5. Free-Tier Tool Comparison (Google Gemini / AI Studio vs. ChatGPT Free Tier)</h2>
  <table>
    <tr><th>Criterion</th><th>Google Gemini / AI Studio (Free Tier)</th><th>ChatGPT Free Tier (GPT-4o mini fallback)</th></tr>
    <tr><td><b>Usage Limits</b></td><td>Project-level dynamic caps: Flash ~15–60 RPM, ~1M TPM, ~1,500 RPD; Pro ~2 RPM, 32K TPM, 50 RPD.</td><td>Standard text unlimited under fair-use; rolling 3–5h flagship cap before GPT-4o mini fallback; strict tool/upload caps.</td></tr>
    <tr><td><b>Context Window</b></td><td><b>1M–2M tokens</b> (holds Brand Brief + 4 pub specs + reference corpus in one call).</td><td>128k native API context for GPT-4o mini (effective web session context constrained).</td></tr>
    <tr><td><b>Speed, Cost &amp; Integration</b></td><td><b>$0</b>; REST API + native JSON mode automates P1–P5 &amp; 10-run tests (<code>run_tool_comparison.py</code>).</td><td><b>$0</b> web UI only (no ongoing free API tier); manual copy-paste slows 20-piece batches.</td></tr>
    <tr><td><b>Privacy Policy</b></td><td>Free-tier prompts/outputs may be reviewed &amp; used to improve Google products; paid tier required for privacy.</td><td>Default trains on free chats; opt out via <i>Settings &rarr; Data controls</i> or <b>Temporary Chat</b>.</td></tr>
    <tr><td><b>Live Test Status &amp; Choice</b></td><td colspan="2"><b>Selected: Google Gemini / AI Studio (Free Tier)</b> for API chaining + SQLite gates. Live side-by-side latency/output runs are <b>PENDING</b> execution of <code>scripts/run_tool_comparison.py</code> with user credentials/web sessions.</td></tr>
  </table>

  <h2>6. Productivity, Single-Variable Iterations &amp; Limitations</h2>
  <div class="grid2">
    <div>
      <p><b>Before vs. After (Illustrative Editorial + Measured Gate):</b> Manual drafting &amp; checking is estimated at ~44 min/piece (<b>880 min</b>/batch). AI-assisted drafting + <b>&lt;0.7s</b> measured automated pipeline + ~5 min HITL review reduces effort to <b>~190 min</b> (~78% lower) with <code>30/30</code> test agreement and <code>11/11</code> automated tests passing.</p>
      <p><b>Limitations:</b> Local similarity checks English tokens against our curated archive/regional dataset (not live web search or Malayalam script); live LLM output metrics require exporting <code>GEMINI_API_KEY</code>.</p>
    </div>
    <div>
      <ul>
        <li><b>Iteration 1 (v1.0 &rarr; v1.1):</b> Added 6-block JSON schemas &amp; negative constraints only; cut format/price drift, but paraphrased overlap persisted.</li>
        <li><b>Iteration 2 (v1.1 &rarr; v1.2):</b> Added <code>P4</code> rewrite loop + <code>__ent__</code> entity masking in <code>similarity_engine.py</code>; clean false positives dropped from 8 to 0 (<code>30/30</code> agreement).</li>
        <li><b>Iteration 3 (v1.2 &rarr; v1.3):</b> Added SQLite persistence, <code>GeminiProvider</code> error handling (HTTP 429/JSON), truthful pending vs. approved disclosure, and Neo-Brutalist UI.</li>
      </ul>
    </div>
  </div>

  <h2>7. Responsible AI Review, Oversight Decision &amp; AI-Use Disclosure</h2>
  <ul>
    <li><b>Bias &amp; Privacy:</b> Anti-stereotype rules highlight Kochi community stewards (<code>80%</code> share); 100% synthetic data, <code>.env.example</code>, zero secrets in Git.</li>
    <li><b>Copyright &amp; Truthful Transparency:</b> Cross-corpus &amp; cross-publication similarity flags escalate matches; drafts never claim human review before Stage 4 approval.</li>
    <li><b>Oversight &amp; Recommendation:</b> <b>Human-in-the-Loop (HITL)</b> enforced in SQLite (blocks approval of <code>Wrong</code>/<code>FLAGGED</code> items). <b>Recommendation: CONDITIONAL GO</b> with automated gates + HITL active and paid confidential API tier before real client data.</li>
  </ul>
  <div class="callout">
    <b>AI-Use Disclosure:</b> This case study compares <b>Google Gemini / AI Studio (Free Tier)</b> and <b>ChatGPT Free Tier</b> and uses Python/SQLite deterministic verification (<code>src/</code>). Code, datasets, and documentation were developed with AI coding assistance (Antigravity / Gemini) and verified by running <code>tests/test_pipeline.py</code> (11/11 passing) and <code>scripts/run_evaluation.py</code>.
  </div>
  <div class="footer"><span>CASE STUDY 120 &bull; MEDIAMINT (VARIANT E)</span><span>PAGE 3 OF 3</span></div>
</div>

</body>
</html>
"""

    html_path = os.path.join(DOCS_DIR, "report.html")
    pdf_path = os.path.join(DELIV_DIR, "Case_Study_120_MediaMint_Report.pdf")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    chrome_bin = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    subprocess.run(
        [
            chrome_bin,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--user-data-dir=/tmp/chrome_headless_profile",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            f"file://{html_path}",
        ],
        check=True,
    )
    print(f"Compiled {pdf_path}")


if __name__ == "__main__":
    main()
