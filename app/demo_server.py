"""Neo-Brutalist 20-Screen SQLite-Backed Web Studio for MediaMint Case Study 120 (Variant E).

Run: python3 Case_Study_120_MediaMint/app/demo_server.py
Open: http://127.0.0.1:8765
"""

from __future__ import annotations

import csv
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from src.llm_provider import ProviderError  # noqa: E402
from src.pipeline import MediaMintPipeline  # noqa: E402


DATA_DIR = os.path.join(BASE_DIR, "data")
PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")
RES_DIR = os.path.join(BASE_DIR, "results")


def create_pipeline() -> MediaMintPipeline:
    p = MediaMintPipeline(DATA_DIR)
    if not p.db.list_content_calendar():
        p.run_20_piece_audit(persist=True)
    if not p.db.list_test_cases():
        p.run_30_test_cases(persist=True)
    if not p.db.list_reliability_runs():
        p.run_10_reliability_checks(persist=True)
    return p


PIPELINE = create_pipeline()

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>MEDIAMINT // CONTENT OPERATIONS (Case Study 120 — Variant E)</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600;700&family=Inter:wght@400;600;700;800&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #F5F3ED;
      --ink: #171717;
      --lime: #D7FF38;
      --cobalt: #315BFF;
      --orange: #FF6B35;
      --red: #F04438;
      --success: #B9F227;
      --surface: #FFFFFF;
      --border: 2px solid #171717;
      --border-heavy: 3px solid #171717;
      --shadow-hard: 4px 4px 0px #171717;
      --font-head: 'Space Grotesk', system-ui, -apple-system, sans-serif;
      --font-body: 'Inter', system-ui, -apple-system, sans-serif;
      --font-mono: 'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace;
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { transition: none !important; animation: none !important; }
    }
    body.reduced-motion *, body.reduced-motion *::before, body.reduced-motion *::after {
      transition: none !important; animation: none !important;
    }
    * { box-sizing: border-box; border-radius: 0px; }
    html, body { margin: 0; padding: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); overflow-x: hidden; }

    /* Layout Shell */
    .topbar {
      background: var(--ink); color: var(--surface); border-bottom: var(--border-heavy);
      padding: 12px 20px; display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;
    }
    .wordmark-wrap { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
    .wordmark {
      font-family: var(--font-head); font-size: 24px; font-weight: 700; letter-spacing: -0.04em;
      background: var(--lime); color: var(--ink); padding: 4px 10px; border: 2px solid var(--surface);
    }
    .subbrand { font-family: var(--font-mono); font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--lime); }
    .top-meta { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .mono-pill {
      font-family: var(--font-mono); font-size: 11px; font-weight: 700; text-transform: uppercase;
      padding: 5px 10px; border: 2px solid var(--surface); background: var(--ink); color: var(--surface);
    }
    .mono-pill.live { background: var(--success); color: var(--ink); border-color: var(--ink); }
    .mono-pill.demo { background: var(--orange); color: var(--ink); border-color: var(--surface); }

    .shell { display: grid; grid-template-columns: 255px minmax(0, 1fr); min-height: calc(100vh - 64px); }
    .sidebar {
      background: var(--surface); border-right: var(--border-heavy); padding: 14px 12px;
      display: flex; flex-direction: column; gap: 14px;
    }
    .nav-group-title {
      font-family: var(--font-mono); font-size: 10.5px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.08em; color: var(--ink); background: var(--bg); padding: 4px 8px; border: var(--border);
      margin-bottom: 6px;
    }
    .nav-btn {
      width: 100%; text-align: left; background: var(--surface); color: var(--ink); border: 2px solid transparent;
      padding: 7px 9px; font-family: var(--font-body); font-size: 12.5px; font-weight: 700;
      cursor: pointer; display: flex; justify-content: space-between; align-items: center; margin-bottom: 3px;
      transition: transform 0.08s ease, background-color 0.08s ease;
    }
    .nav-btn:hover { background: var(--lime); border-color: var(--ink); transform: translate(-1px, -1px); }
    .nav-btn.active { background: var(--cobalt); color: var(--surface); border: var(--border); box-shadow: 3px 3px 0 var(--ink); }
    .nav-num { font-family: var(--font-mono); font-size: 10px; opacity: 0.85; }

    .mobile-nav { display: none; padding: 10px 14px; background: var(--surface); border-bottom: var(--border-heavy); }
    .mobile-nav select { width: 100%; font-family: var(--font-head); font-weight: 700; }

    .main { padding: 20px 24px 48px; min-width: 0; }
    .screen { display: none; }
    .screen.active { display: block; }

    .page-head {
      display: flex; justify-content: space-between; align-items: flex-end; flex-wrap: wrap; gap: 12px;
      border-bottom: var(--border-heavy); padding-bottom: 12px; margin-bottom: 18px;
    }
    .eyebrow {
      font-family: var(--font-mono); font-size: 11px; font-weight: 700; text-transform: uppercase;
      background: var(--lime); border: var(--border); padding: 2px 8px; display: inline-block; margin-bottom: 6px;
    }
    h1.page-title { font-family: var(--font-head); font-size: 30px; font-weight: 700; margin: 0; letter-spacing: -0.03em; text-transform: uppercase; }
    h2 { font-family: var(--font-head); font-size: 17px; font-weight: 700; text-transform: uppercase; margin: 0 0 10px; letter-spacing: -0.01em; }
    h3 { font-family: var(--font-head); font-size: 14px; font-weight: 700; text-transform: uppercase; margin: 12px 0 6px; }

    /* Cards & Grids */
    .card { background: var(--surface); border: var(--border-heavy); padding: 16px; margin-bottom: 16px; box-shadow: var(--shadow-hard); }
    .card.flat { box-shadow: none; border: var(--border); }
    .card.lime { background: var(--lime); }
    .card.cobalt { background: var(--cobalt); color: var(--surface); }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
    .grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
    .asym-grid { display: grid; grid-template-columns: 1.35fr 0.65fr; gap: 16px; }

    /* Big Editorial KPIs */
    .kpi { background: var(--surface); border: var(--border-heavy); padding: 14px; box-shadow: var(--shadow-hard); }
    .kpi.accent-lime { background: var(--lime); }
    .kpi.accent-cobalt { background: var(--cobalt); color: var(--surface); }
    .kpi.accent-red { background: var(--red); color: var(--surface); }
    .kpi.accent-orange { background: var(--orange); color: var(--ink); }
    .kpi-label { font-family: var(--font-mono); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; }
    .kpi-num { font-family: var(--font-head); font-size: 40px; font-weight: 700; line-height: 1.05; margin: 6px 0 2px; }
    .kpi-sub { font-size: 12px; font-weight: 600; }

    /* Controls */
    label { display: block; font-family: var(--font-mono); font-size: 11px; font-weight: 700; text-transform: uppercase; margin: 10px 0 5px; }
    input, select, textarea {
      width: 100%; background: var(--surface); color: var(--ink); border: var(--border);
      padding: 10px; font-family: var(--font-body); font-size: 13.5px;
    }
    input:focus, select:focus, textarea:focus { outline: 3px solid var(--cobalt); outline-offset: 1px; }
    textarea { min-height: 120px; line-height: 1.5; }

    .btn-row { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 12px; }
    .btn {
      font-family: var(--font-head); font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.02em;
      padding: 10px 15px; border: var(--border); cursor: pointer; background: var(--surface); color: var(--ink);
      transition: transform 0.08s ease, box-shadow 0.08s ease;
    }
    .btn:hover:not(:disabled) { transform: translate(-2px, -2px); box-shadow: 3px 3px 0 var(--ink); }
    .btn:active:not(:disabled) { transform: translate(2px, 2px); box-shadow: none; }
    .btn:disabled { opacity: 0.45; cursor: not-allowed; background: #E5E5E5; }
    .btn-lime { background: var(--lime); color: var(--ink); }
    .btn-black { background: var(--ink); color: var(--surface); }
    .btn-cobalt { background: var(--cobalt); color: var(--surface); }
    .btn-red { background: var(--red); color: var(--surface); }
    .btn-orange { background: var(--orange); color: var(--ink); }
    .btn-success { background: var(--success); color: var(--ink); }

    /* Badges */
    .badge {
      display: inline-block; font-family: var(--font-mono); font-size: 10.5px; font-weight: 700; text-transform: uppercase;
      padding: 3px 7px; border: var(--border); background: var(--surface); color: var(--ink);
    }
    .badge.ok, .badge.approved { background: var(--success); color: var(--ink); }
    .badge.flagged, .badge.error { background: var(--red); color: var(--surface); }
    .badge.warn, .badge.pending { background: var(--orange); color: var(--ink); }
    .badge.info { background: var(--cobalt); color: var(--surface); }

    /* Tables */
    .table-wrap { width: 100%; overflow-x: auto; border: var(--border); background: var(--surface); }
    table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
    th, td { border: 1.5px solid var(--ink); padding: 8px 10px; text-align: left; vertical-align: top; }
    th { background: var(--ink); color: var(--surface); font-family: var(--font-mono); font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }
    tbody tr:nth-child(even) { background: var(--bg); }
    .mono { font-family: var(--font-mono); font-size: 12px; }

    /* Originality Checker Highlighting */
    .orig-panel { border: var(--border-heavy); padding: 14px; background: var(--surface); margin-top: 10px; }
    .orig-panel.flagged { border-color: var(--ink); background: #FFF5F5; border-left: 8px solid var(--red); }
    .orig-panel.clean { border-color: var(--ink); background: #F8FFE5; border-left: 8px solid var(--success); }
    mark.overlap-span {
      background: var(--red); color: var(--surface); padding: 1px 4px; font-weight: 700;
      border: 1px solid var(--ink);
    }
    .diff-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 10px; }
    .diff-before { border: var(--border); background: #FFF0EE; padding: 12px; }
    .diff-after { border: var(--border); background: #F1FFC4; padding: 12px; }

    pre {
      background: var(--ink); color: var(--lime); padding: 12px; border: var(--border);
      font-family: var(--font-mono); font-size: 11.8px; overflow-x: auto; line-height: 1.45; margin: 0;
    }
    .notice { border: var(--border); background: var(--bg); padding: 10px 12px; font-size: 12.5px; font-weight: 600; margin: 10px 0; }
    .empty-state { border: 2px dashed var(--ink); padding: 24px; text-align: center; background: var(--surface); font-family: var(--font-mono); font-size: 12px; }

    /* Progress & Toast */
    .progress-track { width: 100%; height: 18px; border: var(--border); background: var(--surface); margin: 6px 0; }
    .progress-fill { height: 100%; background: var(--cobalt); border-right: var(--border); transition: width 0.25s ease; }
    .toast {
      position: fixed; bottom: 18px; right: 18px; z-index: 9999; background: var(--ink); color: var(--lime);
      border: 3px solid var(--lime); padding: 12px 16px; font-family: var(--font-mono); font-size: 12px;
      font-weight: 700; display: none; max-width: 380px; box-shadow: 4px 4px 0 var(--cobalt);
    }
    .loading-bar { display: none; background: var(--lime); border: var(--border); padding: 8px 12px; font-family: var(--font-mono); font-size: 12px; font-weight: 700; margin-bottom: 12px; }

    @media (max-width: 980px) {
      .shell { grid-template-columns: 1fr; }
      .sidebar { display: none; }
      .mobile-nav { display: block; }
      .grid-4, .grid-3, .grid-2, .asym-grid, .diff-cols { grid-template-columns: 1fr; }
      h1.page-title { font-size: 24px; }
      .kpi-num { font-size: 32px; }
    }
  </style>
</head>
<body>

<header class="topbar">
  <div class="wordmark-wrap">
    <div class="wordmark">MEDIAMINT</div>
    <div>
      <div style="font-family:var(--font-head);font-weight:700;font-size:14px;">CONTENT OPERATIONS // CASE STUDY 120 (VARIANT E)</div>
      <div class="subbrand">KOCHI &bull; 4 REGIONAL PUBLICATIONS &bull; FICTIONAL TRAVEL ARTICLES &bull; SQLITE PERSISTENT</div>
    </div>
  </div>
  <div class="top-meta">
    <span class="mono-pill" id="topProviderPill">PROVIDER: LOADING</span>
    <span class="mono-pill" id="topDbPill">SQLITE: CONNECTED</span>
  </div>
</header>

<div class="mobile-nav">
  <label for="mobileScreenSelect">Navigate Screen (20 Views)</label>
  <select id="mobileScreenSelect" onchange="goScreen(this.value)"></select>
</div>

<div class="shell">
  <aside class="sidebar" id="sidebarNav"></aside>

  <main class="main">
    <div id="loadingBanner" class="loading-bar">[PROCESSING] EXECUTING PIPELINE STAGE &amp; UPDATING SQLITE...</div>

    <!-- 1. DASHBOARD -->
    <section id="scr-dashboard" class="screen active">
      <div class="page-head">
        <div>
          <span class="eyebrow">01 // OVERVIEW</span>
          <h1 class="page-title">CONTENT OPERATIONS</h1>
        </div>
        <div class="btn-row" style="margin:0">
          <button class="btn btn-lime" onclick="goScreen('generator')">+ Generate New Content</button>
          <button class="btn btn-black" onclick="goScreen('originality')">Open Originality Checker</button>
        </div>
      </div>

      <div class="grid-4" id="dashKpis"></div>

      <div class="asym-grid" style="margin-top:16px">
        <div class="card">
          <h2>Originality Verification Overview (20-Piece Regional Batch)</h2>
          <p style="font-size:13px;margin-bottom:10px;">Business Question: <b>Which pieces risk copying existing text?</b> Automated 5-gram + LCS + slogan screening flagged <b>6 pieces</b> (<span class="mono">PC-03, PC-05, PC-07, PC-11, PC-14, PC-19</span>); all 6 passed after <span class="mono">P4</span> rewriting.</p>
          <div id="dashOriginalityBars"></div>
          <div class="btn-row">
            <button class="btn btn-cobalt" onclick="goScreen('originality')">Inspect Highlighted Overlaps</button>
            <button class="btn" onclick="goScreen('comparison')">View Before/After Diffs</button>
          </div>
        </div>
        <div class="card lime">
          <h2>4-Stage Workflow Status</h2>
          <div id="dashWorkflowProgress"></div>
          <div class="notice" style="background:#FFFFFF">Human-in-the-Loop (HITL) enforcement active: no piece may publish without explicit manager approval.</div>
        </div>
      </div>

      <div class="card">
        <h2>Recent SQLite Audit Activity</h2>
        <div class="table-wrap"><table id="dashRecentTable"></table></div>
      </div>
    </section>

    <!-- 2. BRAND SETUP -->
    <section id="scr-brand_setup" class="screen">
      <div class="page-head"><div><span class="eyebrow">02 // CONFIGURATION</span><h1 class="page-title">BRAND SETUP</h1></div></div>
      <div class="grid-2">
        <div class="card"><h2>Approved Brand Identity</h2><div id="brandSummaryBox"></div></div>
        <div class="card"><h2>Verified Tours &amp; Banned Claims</h2><div id="brandToursBox"></div></div>
      </div>
    </section>

    <!-- 3. BRAND VOICE ANALYSIS -->
    <section id="scr-voice_analysis" class="screen">
      <div class="page-head"><div><span class="eyebrow">03 // STAGE 1 (P1)</span><h1 class="page-title">BRAND VOICE ANALYSIS</h1></div></div>
      <div class="card">
        <h2>Evidence-Backed Style Profile (Extracted from 3 Sample Posts)</h2>
        <div id="voiceMetricsBox"></div>
      </div>
    </section>

    <!-- 4. SAMPLE POSTS -->
    <section id="scr-sample_posts" class="screen">
      <div class="page-head"><div><span class="eyebrow">04 // EXEMPLARS</span><h1 class="page-title">THREE SAMPLE POSTS</h1></div></div>
      <div class="grid-3" id="samplePostsGrid"></div>
    </section>

    <!-- 5. CONTENT GENERATOR -->
    <section id="scr-generator" class="screen">
      <div class="page-head"><div><span class="eyebrow">05 // STAGE 2 (P2)</span><h1 class="page-title">CONTENT GENERATOR</h1></div></div>
      <div class="grid-2">
        <div class="card">
          <h2>Generate Brand-Style Travel Copy</h2>
          <label>Content ID (Saved to SQLite)</label>
          <input id="genPieceId" value="LIVE-01" />
          <label>Target Regional Publication (Variant E)</label>
          <select id="genPub"></select>
          <label>Content Type</label>
          <select id="genType">
            <option>Print &amp; Digital Feature</option>
            <option>Weekend Lifestyle Column</option>
            <option>Regional Eco-Tourism Digest</option>
            <option>Newsletter &amp; Social Brief</option>
          </select>
          <label>Verified Tour Package</label>
          <select id="genTour"></select>
          <label>Content Topic</label>
          <input id="genTopic" value="Morning pepper godowns and quiet tide along Fort Kochi" />
          <div class="btn-row">
            <button class="btn btn-lime" id="btnGenerate" onclick="generateDraft()">Generate Content (P2) &amp; Run P3 Audit</button>
          </div>
          <div class="notice" id="genModeNotice"></div>
        </div>
        <div class="card">
          <h2>Generated Draft Output &amp; Instant Gate Check</h2>
          <div id="genResultBox"><div class="empty-state">Enter a topic and click GENERATE CONTENT to run Stage 2 &rarr; Stage 3 and persist to SQLite.</div></div>
        </div>
      </div>
    </section>

    <!-- 6. PROMPT LIBRARY -->
    <section id="scr-prompt_library" class="screen">
      <div class="page-head"><div><span class="eyebrow">06 // PROMPT ENGINEERING</span><h1 class="page-title">PROMPT LIBRARY (6 BLOCKS)</h1></div></div>
      <div id="promptLibContainer"></div>
    </section>

    <!-- 7. PROMPT VERSION HISTORY -->
    <section id="scr-prompt_history" class="screen">
      <div class="page-head"><div><span class="eyebrow">07 // ITERATIONS</span><h1 class="page-title">PROMPT VERSION HISTORY</h1></div></div>
      <div class="card"><div class="table-wrap"><table id="promptHistoryTable"></table></div></div>
    </section>

    <!-- 8. CONTENT VALIDATION -->
    <section id="scr-validation_editor" class="screen">
      <div class="page-head"><div><span class="eyebrow">08 // STAGE 3 ENTRY</span><h1 class="page-title">CONTENT VALIDATION</h1></div></div>
      <div class="card">
        <h2>Inspect or Edit Any Draft &amp; Trigger Stage 3 Gates</h2>
        <div class="grid-3">
          <div><label>Piece ID</label><input id="valPieceId" value="PC-03" /></div>
          <div><label>Publication</label><select id="valPub"></select></div>
          <div><label>Tour ID</label><select id="valTour"></select></div>
        </div>
        <label>Load Preset Case</label>
        <div class="btn-row">
          <button class="btn btn-red" onclick="loadWorkspacePiece('PC-03')">PC-03 (Copied EXT-04)</button>
          <button class="btn btn-red" onclick="loadWorkspacePiece('PC-07')">PC-07 (EXT-01 + Slogan)</button>
          <button class="btn btn-orange" onclick="loadWorkspacePiece('TC-11')">TC-11 (Wrong Price ₹850)</button>
          <button class="btn btn-cobalt" onclick="loadWorkspacePiece('TC-27')">TC-27 (Unverifiable Ranking)</button>
          <button class="btn btn-success" onclick="loadWorkspacePiece('PC-01')">PC-01 (Clean)</button>
        </div>
        <label>Draft Text</label>
        <textarea id="valDraftText"></textarea>
        <div class="btn-row">
          <button class="btn btn-lime" onclick="evaluateWorkspace(false)">Run Claim &amp; Originality Audit (P3)</button>
          <button class="btn btn-red" onclick="evaluateWorkspace(true)">Rewrite Flagged Text (P4) &amp; Re-Verify</button>
          <button class="btn btn-black" onclick="goScreen('originality')">Jump to Originality Visualizer &rarr;</button>
        </div>
      </div>
    </section>

    <!-- 9. CLAIM VERIFICATION -->
    <section id="scr-claim_verification" class="screen">
      <div class="page-head"><div><span class="eyebrow">09 // STAGE 3A</span><h1 class="page-title">CLAIM VERIFICATION</h1></div></div>
      <div class="card">
        <h2>Per-Claim Evidence Audit (Brand Brief Never Proves External Claims)</h2>
        <div id="claimDetailContainer"><div class="empty-state">Select or audit a piece in Content Validation to inspect claims.</div></div>
      </div>
    </section>

    <!-- 10. ORIGINALITY & SIMILARITY CHECKER -->
    <section id="scr-originality" class="screen">
      <div class="page-head">
        <div><span class="eyebrow">10 // STAGE 3B &amp; 3C — SPECIAL REQUIREMENT</span><h1 class="page-title">ORIGINALITY &amp; SIMILARITY CHECKER</h1></div>
        <div class="btn-row" style="margin:0">
          <button class="btn btn-red" onclick="loadWorkspacePiece('PC-03'); evaluateWorkspace(false);">Load PC-03</button>
          <button class="btn btn-red" onclick="loadWorkspacePiece('PC-14'); evaluateWorkspace(false);">Load PC-14 (Slogan)</button>
          <button class="btn btn-lime" onclick="evaluateWorkspace(true)">Run P4 Rewrite Now</button>
        </div>
      </div>
      <div id="originalityContainer"></div>
      <div class="card" style="margin-top:16px">
        <h2>All 20 Regional Pieces — Similarity Audit Summary</h2>
        <div class="table-wrap"><table id="orig20Table"></table></div>
      </div>
    </section>

    <!-- 11. REWRITING INTERFACE -->
    <section id="scr-rewriting" class="screen">
      <div class="page-head"><div><span class="eyebrow">11 // STAGE 3D (P4)</span><h1 class="page-title">REWRITING INTERFACE</h1></div></div>
      <div class="card" id="rewritingActiveCard"></div>
      <div class="card">
        <h2>All SQLite Rewriting Records</h2>
        <div class="table-wrap"><table id="rewriteScreenTable"></table></div>
      </div>
    </section>

    <!-- 12. BEFORE-AND-AFTER COMPARISON -->
    <section id="scr-comparison" class="screen">
      <div class="page-head"><div><span class="eyebrow">12 // SPECIAL REQUIREMENT DIFF</span><h1 class="page-title">BEFORE &amp; AFTER COMPARISON</h1></div></div>
      <div id="beforeAfterAllContainer"></div>
    </section>

    <!-- 13. HUMAN APPROVAL -->
    <section id="scr-approval" class="screen">
      <div class="page-head"><div><span class="eyebrow">13 // STAGE 4 HITL GATE</span><h1 class="page-title">HUMAN APPROVAL &amp; DISCLOSURE</h1></div></div>
      <div class="grid-2">
        <div class="card">
          <h2>Active Piece Sign-Off</h2>
          <label>Select Content Item from SQLite</label>
          <select id="hitlSelect" onchange="syncHitlSelection()"></select>
          <div id="hitlPiecePreview" class="notice"></div>
          <label>Editorial Manager Name</label>
          <input id="hitlManager" value="Atharva (Editorial Manager)" />
          <label>Manager Decision Notes</label>
          <input id="hitlNotes" value="Verified claims, originality clearance, and truthful disclosure." />
          <div class="btn-row">
            <button class="btn btn-success" onclick="submitApproval('APPROVED')">Approve &amp; Apply Human-Reviewed Disclosure</button>
            <button class="btn btn-orange" onclick="submitApproval('REJECTED')">Reject for Revision</button>
          </div>
          <div id="hitlOutcomeBanner" style="margin-top:12px"></div>
        </div>
        <div class="card">
          <h2>Truthful Disclosure Policy</h2>
          <div class="notice"><b>Pre-Approval (Pending):</b><br/><span class="mono" id="pendingDiscPreview"></span></div>
          <div class="notice" style="background:#F1FFC4"><b>Post-Approval (Human Reviewed):</b><br/><span class="mono" id="approvedDiscPreview"></span></div>
          <p style="font-size:12.5px">Attempting to approve any item marked <span class="badge error">WRONG</span> or <span class="badge error">FLAGGED</span> is blocked at both SQLite and API layers.</p>
        </div>
      </div>
    </section>

    <!-- 14. CONTENT CALENDAR -->
    <section id="scr-calendar" class="screen">
      <div class="page-head"><div><span class="eyebrow">14 // SQLITE SCHEDULE</span><h1 class="page-title">CONTENT CALENDAR</h1></div></div>
      <div class="card"><div class="table-wrap"><table id="calendarFullTable"></table></div></div>
    </section>

    <!-- 15. AI TOOL COMPARISON -->
    <section id="scr-tool_comparison" class="screen">
      <div class="page-head"><div><span class="eyebrow">15 // FREE-TIER BENCHMARK</span><h1 class="page-title">AI TOOL COMPARISON</h1></div></div>
      <div class="card">
        <h2>Google Gemini / AI Studio vs. ChatGPT Free Tier</h2>
        <div class="table-wrap"><table id="toolCompFullTable"></table></div>
        <div class="notice">Live side-by-side runner command (no secrets stored): <span class="mono">python3 Case_Study_120_MediaMint/scripts/run_tool_comparison.py --mode interactive</span></div>
      </div>
    </section>

    <!-- 16. VALIDATION DASHBOARD -->
    <section id="scr-validation_dash" class="screen">
      <div class="page-head"><div><span class="eyebrow">16 // 30 TEST CASES</span><h1 class="page-title">VALIDATION DASHBOARD</h1></div></div>
      <div class="grid-4" id="valSummaryKpis" style="margin-bottom:16px"></div>
      <div class="card"><div class="table-wrap"><table id="val30FullTable"></table></div></div>
    </section>

    <!-- 17. RELIABILITY TESTING -->
    <section id="scr-reliability" class="screen">
      <div class="page-head"><div><span class="eyebrow">17 // 10-RUN CONSISTENCY &amp; FIXES</span><h1 class="page-title">RELIABILITY TESTING</h1></div></div>
      <div class="card">
        <h2>10-Run Reliability Matrix</h2>
        <div class="table-wrap"><table id="rel10FullTable"></table></div>
      </div>
      <div class="card">
        <h2>Documented Hallucination &amp; Error Log</h2>
        <div class="table-wrap"><table id="hallucinationTable"></table></div>
      </div>
    </section>

    <!-- 18. RESPONSIBLE AI REVIEW -->
    <section id="scr-responsible_ai" class="screen">
      <div class="page-head"><div><span class="eyebrow">18 // GOVERNANCE</span><h1 class="page-title">RESPONSIBLE AI REVIEW</h1></div></div>
      <div class="grid-2" id="raiGrid"></div>
    </section>

    <!-- 19. AUDIT HISTORY -->
    <section id="scr-audit_history" class="screen">
      <div class="page-head"><div><span class="eyebrow">19 // SQLITE LOGS</span><h1 class="page-title">AUDIT HISTORY</h1></div></div>
      <div class="card"><div class="table-wrap"><table id="auditLogFullTable"></table></div></div>
    </section>

    <!-- 20. SETTINGS -->
    <section id="scr-settings" class="screen">
      <div class="page-head"><div><span class="eyebrow">20 // SYSTEM CONFIG</span><h1 class="page-title">SETTINGS &amp; DIAGNOSTICS</h1></div></div>
      <div class="grid-2">
        <div class="card">
          <h2>Provider &amp; Storage Status</h2>
          <div id="settingsStatusBox"></div>
        </div>
        <div class="card">
          <h2>Accessibility &amp; Interface Preferences</h2>
          <p style="font-size:13px">Global Neo-Brutalist Design System tokens (<span class="mono">#F5F3ED</span>, <span class="mono">#171717</span>, <span class="mono">#D7FF38</span>, <span class="mono">#315BFF</span>, <span class="mono">#FF6B35</span>, <span class="mono">#F04438</span>, <span class="mono">#B9F227</span>). Supports <span class="mono">prefers-reduced-motion</span>.</p>
          <div class="btn-row">
            <button class="btn btn-black" onclick="toggleReducedMotion()">Toggle Reduced Motion</button>
            <button class="btn btn-lime" onclick="refreshAll()">Reload SQLite State</button>
          </div>
        </div>
      </div>
    </section>
  </main>
</div>

<div class="toast" id="toastBox"></div>

<script>
const SCREENS = [
  { group: "OPERATIONS", id: "dashboard", num: "01", label: "Dashboard" },
  { group: "OPERATIONS", id: "brand_setup", num: "02", label: "Brand Setup" },
  { group: "OPERATIONS", id: "voice_analysis", num: "03", label: "Brand Voice Analysis" },
  { group: "OPERATIONS", id: "sample_posts", num: "04", label: "Sample Posts" },
  { group: "GENERATION & PROMPTS", id: "generator", num: "05", label: "Content Generator" },
  { group: "GENERATION & PROMPTS", id: "prompt_library", num: "06", label: "Prompt Library" },
  { group: "GENERATION & PROMPTS", id: "prompt_history", num: "07", label: "Prompt Version History" },
  { group: "STAGE 3 CHECKS", id: "validation_editor", num: "08", label: "Content Validation" },
  { group: "STAGE 3 CHECKS", id: "claim_verification", num: "09", label: "Claim Verification" },
  { group: "STAGE 3 CHECKS", id: "originality", num: "10", label: "Originality & Similarity" },
  { group: "STAGE 3 CHECKS", id: "rewriting", num: "11", label: "Rewriting Interface" },
  { group: "STAGE 3 CHECKS", id: "comparison", num: "12", label: "Before & After Diff" },
  { group: "STAGE 4 & EVIDENCE", id: "approval", num: "13", label: "Human Approval (HITL)" },
  { group: "STAGE 4 & EVIDENCE", id: "calendar", num: "14", label: "Content Calendar" },
  { group: "STAGE 4 & EVIDENCE", id: "tool_comparison", num: "15", label: "AI Tool Comparison" },
  { group: "STAGE 4 & EVIDENCE", id: "validation_dash", num: "16", label: "Validation Dashboard" },
  { group: "STAGE 4 & EVIDENCE", id: "reliability", num: "17", label: "Reliability Testing" },
  { group: "GOVERNANCE", id: "responsible_ai", num: "18", label: "Responsible AI Review" },
  { group: "GOVERNANCE", id: "audit_history", num: "19", label: "Audit History" },
  { group: "GOVERNANCE", id: "settings", num: "20", label: "Settings" }
];

let STATE = null;
let ACTIVE_AUDIT = null;
let CURRENT_SCREEN = "dashboard";

function esc(v) {
  return String(v ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function badge(text, cls) {
  return `<span class="badge ${cls}">${esc(text)}</span>`;
}

function scoreBadge(score) {
  if (score === "Correct" || score === "PASS" || score === "APPROVED") return badge(score, "ok");
  if (score === "Wrong" || score === "FLAGGED" || score === "HIGH") return badge(score, "flagged");
  if (score === "Partly correct" || score === "MEDIUM" || score === "REJECTED") return badge(score, "warn");
  return badge(score, "info");
}

function highlightText(text, spans) {
  let out = esc(text);
  (spans || []).forEach(sp => {
    if (!sp) return;
    const pat = esc(sp).replace(/[.*+?^${}()|[\\]\\\\]/g, "\\\\$&");
    out = out.replace(new RegExp(pat, "gi"), m => `<mark class="overlap-span">${m}</mark>`);
  });
  return out;
}

function showToast(msg) {
  const el = document.getElementById("toastBox");
  el.textContent = msg;
  el.style.display = "block";
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => { el.style.display = "none"; }, 3400);
}

function setLoading(on) {
  document.getElementById("loadingBanner").style.display = on ? "block" : "none";
}

function buildNav() {
  const sidebar = document.getElementById("sidebarNav");
  const mobile = document.getElementById("mobileScreenSelect");
  const groups = {};
  SCREENS.forEach(s => { (groups[s.group] = groups[s.group] || []).push(s); });

  sidebar.innerHTML = Object.entries(groups).map(([g, items]) => `
    <div>
      <div class="nav-group-title">${esc(g)}</div>
      ${items.map(s => `
        <button class="nav-btn ${s.id === CURRENT_SCREEN ? "active" : ""}" id="nav-${s.id}" onclick="goScreen('${s.id}')">
          <span>${esc(s.label)}</span><span class="nav-num">${s.num}</span>
        </button>`).join("")}
    </div>`).join("");

  mobile.innerHTML = SCREENS.map(s => `<option value="${s.id}">${s.num} — ${esc(s.label)}</option>`).join("");
  mobile.value = CURRENT_SCREEN;
}

function goScreen(id) {
  CURRENT_SCREEN = id;
  document.querySelectorAll(".screen").forEach(el => el.classList.remove("active"));
  document.getElementById("scr-" + id).classList.add("active");
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
  const activeBtn = document.getElementById("nav-" + id);
  if (activeBtn) activeBtn.classList.add("active");
  document.getElementById("mobileScreenSelect").value = id;
  window.scrollTo({ top: 0, behavior: "auto" });
}

function populateSelects() {
  const pubs = STATE.publications.map(p => `<option value="${esc(p.name)}">${esc(p.name)} (${esc(p.format)})</option>`).join("");
  const tours = STATE.brand_brief.verified_tours.map(t => `<option value="${esc(t.id)}">${esc(t.id)}: ${esc(t.name)} (${t.duration_hours}h, max ${t.max_guests}, ₹${t.price_inr})</option>`).join("");
  ["genPub", "valPub"].forEach(id => { const el = document.getElementById(id); if (!el.innerHTML) el.innerHTML = pubs; });
  ["genTour", "valTour"].forEach(id => { const el = document.getElementById(id); if (!el.innerHTML) el.innerHTML = tours; });
}

function renderAllScreens() {
  const modeLive = STATE.provider_mode === "GEMINI_LIVE";
  const pillEl = document.getElementById("topProviderPill");
  pillEl.textContent = modeLive ? `PROVIDER: GEMINI LIVE (${STATE.provider_model})` : "PROVIDER: OFFLINE DEMO MODE";
  pillEl.className = "mono-pill " + (modeLive ? "live" : "demo");

  const cal = STATE.calendar_db;
  const approvedCount = cal.filter(r => r.approval_status === "APPROVED").length;
  const pendingCount = cal.filter(r => r.approval_status === "PENDING_MANAGER_REVIEW").length;
  const sim20 = STATE.similarity_audit_20;
  const flaggedCount = sim20.filter(r => r.flagged_for_copying === "True").length;
  const rewrittenCount = STATE.rewriting_history.length;

  // 1. Dashboard
  document.getElementById("dashKpis").innerHTML = `
    <div class="kpi accent-lime"><div class="kpi-label">Total Content Generated</div><div class="kpi-num">${cal.length}</div><div class="kpi-sub">4 Regional Publications</div></div>
    <div class="kpi"><div class="kpi-label">Approved Content (HITL)</div><div class="kpi-num">${approvedCount}</div><div class="kpi-sub">Human-Reviewed Disclosure</div></div>
    <div class="kpi accent-red"><div class="kpi-label">Flagged Copying Risks</div><div class="kpi-num">${flaggedCount}</div><div class="kpi-sub">${rewrittenCount} Rewritten &amp; Rechecked</div></div>
    <div class="kpi accent-cobalt"><div class="kpi-label">Pending Human Reviews</div><div class="kpi-num">${pendingCount}</div><div class="kpi-sub">Awaiting Manager Gate</div></div>
  `;

  document.getElementById("dashOriginalityBars").innerHTML = sim20.slice(0, 8).map(r => {
    const pct = Math.min(100, Math.round(parseFloat(r.before_similarity) * 100));
    const afterPct = Math.min(100, Math.round(parseFloat(r.after_similarity) * 100));
    const fl = r.flagged_for_copying === "True";
    return `<div style="margin-bottom:8px">
      <div style="display:flex;justify-content:space-between;font-family:var(--font-mono);font-size:11px;font-weight:700;">
        <span>${esc(r.piece_id)} (${esc(r.publication)})</span>
        <span>${fl ? "[FLAGGED " + pct + "% -> RECHECKED " + afterPct + "%]" : "[PASS " + pct + "%]"}</span>
      </div>
      <div class="progress-track"><div class="progress-fill" style="width:${fl ? afterPct : pct}%;background:${fl ? "var(--success)" : "var(--cobalt)"}"></div></div>
    </div>`;
  }).join("");

  document.getElementById("dashWorkflowProgress").innerHTML = `
    <p class="mono" style="margin:4px 0"><b>STAGE 1 (P1):</b> ${badge("COMPLETE", "ok")} Voice Profile Verified</p>
    <p class="mono" style="margin:4px 0"><b>STAGE 2 (P2):</b> ${badge("COMPLETE", "ok")} ${cal.length} Pieces Persisted</p>
    <p class="mono" style="margin:4px 0"><b>STAGE 3 (P3/P4):</b> ${badge("VERIFIED", "ok")} ${flaggedCount} Flagged &rarr; Rewritten</p>
    <p class="mono" style="margin:4px 0"><b>STAGE 4 (HITL):</b> ${badge(pendingCount + " PENDING", "warn")} ${approvedCount} Approved</p>
  `;

  document.getElementById("dashRecentTable").innerHTML = `
    <thead><tr><th>ID</th><th>Content</th><th>Stage</th><th>Action</th><th>Status</th><th>Actor</th><th>Details</th></tr></thead>
    <tbody>${STATE.audit_history.slice(0, 7).map(r => `
      <tr><td class="mono">${r.id}</td><td class="mono"><b>${esc(r.content_id)}</b></td><td class="mono">${esc(r.stage)}</td>
      <td class="mono">${esc(r.action)}</td><td>${scoreBadge(r.status)}</td><td>${esc(r.actor)}</td><td>${esc(r.details)}</td></tr>`).join("")}
    </tbody>`;

  // 2. Brand Setup
  const b = STATE.brand_brief;
  document.getElementById("brandSummaryBox").innerHTML = `
    <p><b>Brand Name:</b> ${esc(b.brand_name)} (${esc(b.city)}, est. <span class="mono">${b.founded_year}</span>)</p>
    <p><b>Headquarters:</b> ${esc(b.headquarters)}</p>
    <p><b>Tone:</b> ${esc(b.brand_voice.tone)}</p>
    <p><b>Community Revenue Share:</b> <span class="mono">${b.verified_facts.community_revenue_share_percent}%</span> &bull; <b>Max Group Cap:</b> <span class="mono">${b.verified_facts.max_group_cap_overall}</span></p>
    <h3>Style Rules</h3><ul>${b.brand_voice.style_rules.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    <h3>Prohibited Phrases</h3><ul>${b.brand_voice.avoid.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
  `;
  document.getElementById("brandToursBox").innerHTML = `
    <div class="table-wrap"><table>
      <thead><tr><th>ID</th><th>Tour Name</th><th>Hours</th><th>Max</th><th>Price (INR)</th></tr></thead>
      <tbody>${b.verified_tours.map(t => `<tr><td class="mono"><b>${esc(t.id)}</b></td><td>${esc(t.name)}</td><td class="mono">${t.duration_hours}</td><td class="mono">${t.max_guests}</td><td class="mono">₹${t.price_inr}</td></tr>`).join("")}</tbody>
    </table></div>
    <h3>Banned Claims</h3>
    <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">${b.banned_claims.map(c => badge(c, "flagged")).join("")}</div>
  `;

  // 3. Brand Voice Analysis
  const vp = STATE.voice_profile;
  document.getElementById("voiceMetricsBox").innerHTML = `
    <div class="grid-3" style="margin-bottom:12px">
      <div class="card flat"><b>Avg Sentence Length</b><div class="kpi-num">${vp.avg_sentence_words}w</div><div class="mono">Range: ${vp.sentence_length_range[0]}–${vp.sentence_length_range[1]} words</div></div>
      <div class="card flat"><b>Sample Logistics Support</b><div class="kpi-num">3/3</div><div class="mono">Duration, Cap &amp; INR in all samples</div></div>
      <div class="card flat"><b>Mode</b><div style="margin-top:8px">${badge(vp.provider_mode, "info")}</div></div>
    </div>
    <p><b>Tone Descriptors:</b> ${vp.tone_descriptors.map(t => badge(t, "ok")).join(" ")}</p>
    <p><b>Opening Pattern:</b> ${esc(vp.opening_pattern)}</p>
    <p><b>Recurring Vocabulary:</b> <span class="mono">${esc((vp.recurring_vocabulary || []).join(", "))}</span></p>
    <h3>Observed Sample Openings</h3>
    <ul>${(vp.evidence_summary.opening_samples || []).map(o => `<li>${esc(o)}</li>`).join("")}</ul>
  `;

  // 4. Sample Posts
  document.getElementById("samplePostsGrid").innerHTML = STATE.sample_posts.map(s => `
    <div class="card">
      <div style="display:flex;justify-content:space-between;margin-bottom:6px">${badge(s.sample_id, "info")}${badge(s.publication, "ok")}</div>
      <h3>${esc(s.title)}</h3>
      <p style="font-size:13px;line-height:1.5">${esc(s.text)}</p>
    </div>`).join("");

  // 5. Generator notice
  document.getElementById("genModeNotice").innerHTML = modeLive
    ? `Live provider active: <b>${esc(STATE.provider_model)}</b>. Generations call Google Gemini REST API.`
    : `<b>OFFLINE DEMO MODE:</b> No <span class="mono">GEMINI_API_KEY</span> detected. Local deterministic template composer is active and labeled <span class="mono">OFFLINE_DEMO</span>.`;

  // 6 & 7. Prompt Library & History
  document.getElementById("promptLibContainer").innerHTML = STATE.prompt_library.prompts.map(p => `
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px">
        <h2 style="margin:0">${esc(p.prompt_id)}</h2>
        <div>${badge("v" + p.version, "info")} ${badge("6 BLOCKS + JSON CONTRACT", "ok")}</div>
      </div>
      <p style="font-size:13px">${esc(p.purpose)}</p>
      <p class="mono"><b>Placeholders:</b> ${esc(p.placeholders.join(", "))}</p>
      <pre>${esc(JSON.stringify({ six_blocks: p.six_blocks, interface_contract: p.interface_contract }, null, 2))}</pre>
    </div>`).join("");

  document.getElementById("promptHistoryTable").innerHTML = `
    <thead><tr><th>Version</th><th>Date</th><th>Single Change Applied</th><th>Observed Impact / Issue</th></tr></thead>
    <tbody>${STATE.prompt_library.version_history.map(v => `
      <tr><td class="mono"><b>${esc(v.version)}</b></td><td class="mono">${esc(v.date)}</td><td>${esc(v.change)}</td><td>${esc(v.observed_issue)}</td></tr>`).join("")}
    </tbody>`;

  // 10. Originality 20-Piece Table
  document.getElementById("orig20Table").innerHTML = `
    <thead><tr><th>Piece</th><th>Publication</th><th>Matched Source</th><th>Before Sim</th><th>After Sim</th><th>Flag Reason</th><th>Status</th><th>Inspect</th></tr></thead>
    <tbody>${sim20.map(r => {
      const fl = r.flagged_for_copying === "True";
      return `<tr>
        <td class="mono"><b>${esc(r.piece_id)}</b></td><td>${esc(r.publication)}</td><td class="mono">${esc(r.matched_source || "—")}</td>
        <td class="mono">${fl ? badge(r.before_similarity + " (" + r.before_longest_words + "w)", "flagged") : badge(r.before_similarity, "ok")}</td>
        <td class="mono">${badge(r.after_similarity + " (" + r.after_longest_words + "w)", "ok")}</td>
        <td>${esc(r.reason_for_flagging)}</td>
        <td>${scoreBadge(r.final_verification_status)}</td>
        <td><button class="btn" style="padding:4px 8px;font-size:11px" onclick="loadWorkspacePiece('${esc(r.piece_id)}'); evaluateWorkspace(false); goScreen('originality');">Inspect</button></td>
      </tr>`;
    }).join("")}</tbody>`;

  // 11. Rewriting History Screen
  document.getElementById("rewriteScreenTable").innerHTML = STATE.rewriting_history.length ? `
    <thead><tr><th>ID</th><th>Before Sim</th><th>After Sim</th><th>Original Text</th><th>Rewritten Text</th><th>Change Summary</th></tr></thead>
    <tbody>${STATE.rewriting_history.map(r => `
      <tr><td class="mono"><b>${esc(r.content_id)}</b></td><td class="mono">${badge(r.before_similarity, "flagged")}</td>
      <td class="mono">${badge(r.after_similarity, "ok")}</td><td>${esc(r.original_text)}</td><td>${esc(r.rewritten_text)}</td><td>${esc(r.change_summary)}</td></tr>`).join("")}
    </tbody>` : `<tbody><tr><td><div class="empty-state">No rewrites recorded yet.</div></td></tr></tbody>`;

  // 12. Before-and-After Comparison (All Flagged Pieces)
  const flaggedRows = sim20.filter(r => r.flagged_for_copying === "True");
  document.getElementById("beforeAfterAllContainer").innerHTML = flaggedRows.map(r => {
    const spans = (r.flagged_spans || "").split(" | ").filter(Boolean);
    return `<div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <h2 style="margin:0">${esc(r.piece_id)} // ${esc(r.publication)}</h2>
        <div>${badge("MATCHED: " + (r.matched_source || "NONE"), "flagged")} ${badge("SIM: " + r.before_similarity + " -> " + r.after_similarity, "ok")}</div>
      </div>
      <p style="font-size:12.5px;margin:8px 0"><b>Matched Existing Source Passage:</b> <span class="mono">${esc(r.matched_existing_text)}</span></p>
      <div class="diff-cols">
        <div class="diff-before">
          <div style="margin-bottom:6px">${badge("BEFORE (FLAGGED " + r.before_similarity + ")", "flagged")}</div>
          <div style="font-size:13px;line-height:1.5">${highlightText(r.original_text, spans)}</div>
        </div>
        <div class="diff-after">
          <div style="margin-bottom:6px">${badge("AFTER P4 REWRITE (RECHECKED PASS " + r.after_similarity + ")", "ok")}</div>
          <div style="font-size:13px;line-height:1.5">${esc(r.rewritten_text)}</div>
        </div>
      </div>
      <p style="font-size:12px;margin-top:8px"><b>Change Summary:</b> ${esc(r.change_summary)}</p>
    </div>`;
  }).join("");

  // 13. HITL Approval Select & Disclosures
  document.getElementById("pendingDiscPreview").textContent = b.pending_disclosure_line;
  document.getElementById("approvedDiscPreview").textContent = b.approved_disclosure_line;
  const hitlSel = document.getElementById("hitlSelect");
  const prevVal = hitlSel.value;
  hitlSel.innerHTML = cal.map(c => `<option value="${esc(c.content_id)}">${esc(c.content_id)} — ${esc(c.publication)} [${esc(c.approval_status)}]</option>`).join("");
  if (prevVal && cal.some(c => c.content_id === prevVal)) hitlSel.value = prevVal;
  syncHitlSelection();

  // 14. Calendar
  document.getElementById("calendarFullTable").innerHTML = `
    <thead><tr><th>ID</th><th>Date</th><th>Publication</th><th>Type</th><th>Topic</th><th>Claim</th><th>Orig</th><th>Sim</th><th>Rewrite</th><th>Approval</th><th>Disclosure</th><th>Mode</th></tr></thead>
    <tbody>${cal.map(c => `
      <tr><td class="mono"><b>${esc(c.content_id)}</b></td><td class="mono">${esc(c.scheduled_date)}</td><td>${esc(c.publication)}</td><td>${esc(c.content_type)}</td>
      <td>${esc(c.topic)}</td><td>${scoreBadge(c.claim_status)}</td><td>${scoreBadge(c.originality_status)}</td>
      <td class="mono">${c.similarity_score}</td><td class="mono">${esc(c.rewrite_status)}</td><td>${scoreBadge(c.approval_status)}</td>
      <td style="min-width:210px;font-size:11.5px">${esc(c.disclosure)}</td><td class="mono">${esc(c.provider_mode)}</td></tr>`).join("")}
    </tbody>`;

  // 15. Tool Comparison
  document.getElementById("toolCompFullTable").innerHTML = `
    <thead><tr><th>Dimension</th><th>Google Gemini / AI Studio (Free Tier)</th><th>ChatGPT Free Tier (GPT-4o mini fallback)</th></tr></thead>
    <tbody>${STATE.tool_comparison.map(r => `<tr><td><b>${esc(r.dimension)}</b></td><td>${esc(r.google_gemini_ai_studio)}</td><td>${esc(r.chatgpt_free_tier)}</td></tr>`).join("")}</tbody>`;

  // 16. Validation Dashboard (30 cases)
  const tcs = STATE.test_cases_db;
  const tcCounts = { Correct: 0, Wrong: 0, "Partly correct": 0, Unverifiable: 0 };
  tcs.forEach(t => { tcCounts[t.actual_result] = (tcCounts[t.actual_result] || 0) + 1; });
  document.getElementById("valSummaryKpis").innerHTML = `
    <div class="kpi accent-lime"><div class="kpi-label">Correct</div><div class="kpi-num">${tcCounts.Correct}</div></div>
    <div class="kpi accent-red"><div class="kpi-label">Wrong</div><div class="kpi-num">${tcCounts.Wrong}</div></div>
    <div class="kpi accent-orange"><div class="kpi-label">Partly Correct</div><div class="kpi-num">${tcCounts["Partly correct"]}</div></div>
    <div class="kpi accent-cobalt"><div class="kpi-label">Unverifiable</div><div class="kpi-num">${tcCounts.Unverifiable}</div></div>
  `;
  document.getElementById("val30FullTable").innerHTML = `
    <thead><tr><th>Case ID</th><th>Category</th><th>Expected</th><th>Actual</th><th>Match</th><th>Sim</th><th>Explanation</th></tr></thead>
    <tbody>${tcs.map(t => `
      <tr><td class="mono"><b>${esc(t.case_id)}</b></td><td class="mono">${esc(t.category)}</td><td>${esc(t.expected_result)}</td>
      <td>${scoreBadge(t.actual_result)}</td><td>${t.expected_result === t.actual_result ? badge("PASS", "ok") : badge("MISMATCH", "flagged")}</td>
      <td class="mono">${t.similarity_score}</td><td>${esc(t.explanation)}</td></tr>`).join("")}
    </tbody>`;

  // 17. Reliability & Hallucinations
  document.getElementById("rel10FullTable").innerHTML = `
    <thead><tr><th>Run #</th><th>Scope</th><th>Model</th><th>Status</th><th>Valid</th><th>Claim Check</th><th>Similarity Check</th><th>Latency (ms)</th><th>Notes</th></tr></thead>
    <tbody>${STATE.reliability_db.map(r => `
      <tr><td class="mono">${r.run_number}</td><td class="mono">${esc(r.run_scope)}</td><td class="mono">${esc(r.model_name)}</td>
      <td>${badge(r.execution_status, r.execution_status === "SUCCESS" ? "ok" : "flagged")}</td><td class="mono">${r.output_validity ? "TRUE" : "FALSE"}</td>
      <td>${esc(r.claim_check_result)}</td><td>${esc(r.similarity_check_result)}</td><td class="mono">${r.latency_ms}</td><td>${esc(r.error_details)}</td></tr>`).join("")}
    </tbody>`;

  document.getElementById("hallucinationTable").innerHTML = `
    <thead><tr><th>Log ID</th><th>Category</th><th>Case(s)</th><th>Observed Failure</th><th>Root Cause</th><th>Fix Applied</th><th>Post-Fix Status</th></tr></thead>
    <tbody>${STATE.hallucination_log.map(h => `
      <tr><td class="mono"><b>${esc(h.log_id)}</b></td><td>${esc(h.category)}</td><td class="mono">${esc(h.example_case_id)}</td>
      <td>${esc(h.observed_failure)}</td><td>${esc(h.root_cause)}</td><td>${esc(h.fix_applied)}</td><td>${badge(h.post_fix_status, "ok")}</td></tr>`).join("")}
    </tbody>`;

  // 18. Responsible AI Review
  const raiCards = [
    { title: "A. Bias & Cultural Care", cls: "", text: "Prompt constraints block stereotyping or exoticizing descriptions of Kochi, Kumbalanghi, and Vypin communities and highlight local fisher collectives and coir artisans receiving an audited 80% revenue share." },
    { title: "B. Privacy & Zero Secrets", cls: "", text: "Strictly synthetic data (SpiceCoast Journeys). Zero PII or client secrets stored in SQLite. API keys are loaded solely via environment/.env (never committed; .env.example provided)." },
    { title: "C. Copyright & Licence Safety", cls: "", text: "Originality engine compares across reference archives, 3 sample posts, and all 4 regional publication datasets. Scores are explicitly labeled editorial indicators, not proof of plagiarism." },
    { title: "D. Truthful Transparency", cls: "", text: "Drafts before manager approval carry 'pending human editorial review'. Stage 4 updates disclosure to 'reviewed by a human editor' only after explicit manager sign-off." },
    { title: "E. Human-in-the-Loop (HITL)", cls: "cobalt", text: "Every generated/audited piece locks as PENDING_MANAGER_REVIEW in SQLite. Attempting to approve Wrong or FLAGGED content is blocked by backend validation." },
    { title: "F. Final Recommendation: CONDITIONAL GO", cls: "lime", text: "Recommended for MediaMint rollout with P3/P4 automated gates active, HITL manager sign-off mandatory, and a confidential paid Gemini API tier before real client data." }
  ];
  document.getElementById("raiGrid").innerHTML = raiCards.map(c => `<div class="card ${c.cls}"><h2>${esc(c.title)}</h2><p style="font-size:13.5px;line-height:1.5">${esc(c.text)}</p></div>`).join("");

  // 19. Audit History
  document.getElementById("auditLogFullTable").innerHTML = `
    <thead><tr><th>ID</th><th>Content ID</th><th>Stage</th><th>Action</th><th>Status</th><th>Actor</th><th>Details</th><th>Timestamp</th></tr></thead>
    <tbody>${STATE.audit_history.map(r => `
      <tr><td class="mono">${r.id}</td><td class="mono"><b>${esc(r.content_id)}</b></td><td class="mono">${esc(r.stage)}</td>
      <td class="mono">${esc(r.action)}</td><td>${scoreBadge(r.status)}</td><td>${esc(r.actor)}</td><td>${esc(r.details)}</td><td class="mono">${esc(r.created_at)}</td></tr>`).join("")}
    </tbody>`;

  // 20. Settings
  document.getElementById("settingsStatusBox").innerHTML = `
    <p><b>Active Provider Mode:</b> ${badge(STATE.provider_mode, modeLive ? "ok" : "warn")}</p>
    <p><b>Configured Model:</b> <span class="mono">${esc(STATE.provider_model)}</span></p>
    <p><b>SQLite Database Path:</b> <span class="mono">${esc(STATE.db_path)}</span></p>
    <p><b>API Key Exposure Check:</b> ${badge("NO SECRETS IN UI OR GIT", "ok")}</p>
  `;
}

function renderActiveAuditViews(d) {
  ACTIVE_AUDIT = d;
  const flagged = d.flagged_for_copying;
  const spans = d.highlight_spans && d.highlight_spans.length ? d.highlight_spans : d.flagged_spans;

  // Claim Verification Screen (09)
  document.getElementById("claimDetailContainer").innerHTML = `
    <p><b>Piece:</b> <span class="mono">${esc(d.piece_id)}</span> (${esc(d.publication)}) &bull; <b>Overall Claim Score:</b> ${scoreBadge(d.after_claim_status)}</p>
    <div class="table-wrap"><table>
      <thead><tr><th>Claim</th><th>Status</th><th>Reason</th><th>Evidence Reference</th></tr></thead>
      <tbody>${(d.claim_checks || []).map(c => `
        <tr><td><b>${esc(c.claim)}</b></td><td>${scoreBadge(c.status)}</td><td>${esc(c.reason)}</td><td class="mono">${esc(c.evidence_reference)}</td></tr>`).join("")}
      </tbody>
    </table></div>`;

  // Originality & Similarity Checker Screen (10)
  const simPctBefore = Math.round(d.before_similarity * 1000) / 10;
  const simPctAfter = Math.round(d.after_similarity * 1000) / 10;
  document.getElementById("originalityContainer").innerHTML = `
    <div class="orig-panel ${flagged && !d.rewritten ? "flagged" : "clean"}">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px">
        <div>
          <span class="mono"><b>PIECE: ${esc(d.piece_id)}</b></span> &bull;
          ${flagged ? badge("BEFORE RISK: " + d.before_risk_level + " (" + simPctBefore + "%)", "flagged") : badge("RISK: LOW (" + simPctBefore + "%)", "ok")}
          ${d.rewritten ? " &rarr; " + badge("AFTER REWRITE: " + d.after_risk_level + " (" + simPctAfter + "%)", "ok") : ""}
        </div>
        <div>${scoreBadge(d.originality_status)} ${scoreBadge(d.after_claim_status)}</div>
      </div>
      <p style="font-size:12.5px"><b>Matched Source(s):</b> <span class="mono">${esc((d.matched_sources || []).join(", ") || "None")}</span> &bull; <b>Reason:</b> ${esc(d.reason_for_flagging)}</p>
      ${d.matched_existing_text ? `<div class="notice"><b>Matched Existing Source Passage:</b><br/><span class="mono">${esc(d.matched_existing_text)}</span></div>` : ""}
      <div class="diff-cols">
        <div class="diff-before">
          <div style="margin-bottom:6px">${badge("ORIGINAL GENERATED TEXT // " + simPctBefore + "% SIMILARITY", flagged ? "flagged" : "info")}</div>
          <div style="font-size:13px;line-height:1.55">${highlightText(d.original_text, spans)}</div>
        </div>
        <div class="diff-after">
          <div style="margin-bottom:6px">${badge(d.rewritten ? "REWRITTEN & RECHECKED // " + simPctAfter + "% SIMILARITY" : "CURRENT VERIFIED COPY", "ok")}</div>
          <div style="font-size:13px;line-height:1.55">${esc(d.final_copy)}</div>
        </div>
      </div>
      <div class="notice" style="margin-top:10px"><b>Editorial &amp; Legal Caveat:</b> ${esc(d.legal_notice)}</div>
    </div>`;

  // Rewriting Interface Screen (11)
  document.getElementById("rewritingActiveCard").innerHTML = `
    <h2>Active Piece Rewrite Status: <span class="mono">${esc(d.piece_id)}</span></h2>
    <p><b>Rewrite Triggered:</b> ${d.rewritten ? badge("YES — P4 EXECUTED", "ok") : (d.flagged_for_copying ? badge("FLAGGED — CLICK REWRITE", "flagged") : badge("NOT REQUIRED", "info"))}</p>
    <p><b>Change Summary:</b> ${esc(d.change_summary)}</p>
    <div class="btn-row">
      <button class="btn btn-red" onclick="evaluateWorkspace(true)">Execute P4 Rewrite &amp; Re-Check Similarity</button>
      <button class="btn btn-cobalt" onclick="goScreen('approval')">Proceed to Stage 4 Human Approval &rarr;</button>
    </div>`;
}

function loadWorkspacePiece(id) {
  const p = STATE.pieces_20.find(x => x.piece_id === id) || STATE.test_cases_30.find(x => x.case_id === id);
  if (!p) return;
  document.getElementById("valPieceId").value = id;
  document.getElementById("valPub").value = p.publication;
  document.getElementById("valTour").value = p.tour_id;
  document.getElementById("valDraftText").value = p.draft_text || p.text;
  showToast(`Loaded ${id} into Content Validation workspace.`);
}

async function generateDraft() {
  setLoading(true);
  document.getElementById("btnGenerate").disabled = true;
  try {
    const payload = {
      piece_id: document.getElementById("genPieceId").value.trim() || "LIVE-01",
      publication: document.getElementById("genPub").value,
      tour_id: document.getElementById("genTour").value,
      content_type: document.getElementById("genType").value,
      topic: document.getElementById("genTopic").value,
      auto_rewrite: true
    };
    const res = await fetch("/api/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const d = await res.json();
    if (d.error) {
      document.getElementById("genResultBox").innerHTML = `<div class="orig-panel flagged"><b>ERROR:</b> ${esc(d.error)}</div>`;
      showToast("Generation failed: " + d.error);
      return;
    }
    document.getElementById("valPieceId").value = d.piece_id;
    document.getElementById("valPub").value = d.publication;
    document.getElementById("valTour").value = d.tour_id;
    document.getElementById("valDraftText").value = d.final_copy;
    document.getElementById("genResultBox").innerHTML = `
      <div style="margin-bottom:8px">${badge(d.provider_mode, d.provider_mode === "GEMINI_LIVE" ? "ok" : "warn")} ${scoreBadge(d.after_claim_status)} ${scoreBadge(d.originality_status)} ${badge(d.human_approval_status, "info")}</div>
      <h3>${esc(d.generated_headline || d.topic)}</h3>
      <p style="font-size:13.5px;line-height:1.55">${esc(d.final_copy)}</p>
      <div class="btn-row">
        <button class="btn btn-cobalt" onclick="goScreen('originality')">View Originality Check</button>
        <button class="btn btn-black" onclick="goScreen('approval')">Approve in Stage 4</button>
      </div>`;
    renderActiveAuditViews(d);
    await refreshAll();
    showToast(`Generated & audited ${d.piece_id} (${d.provider_mode}).`);
  } finally {
    setLoading(false);
    document.getElementById("btnGenerate").disabled = false;
  }
}

async function evaluateWorkspace(autoRewrite) {
  setLoading(true);
  try {
    const payload = {
      piece_id: document.getElementById("valPieceId").value.trim() || "CUSTOM",
      publication: document.getElementById("valPub").value,
      tour_id: document.getElementById("valTour").value,
      text: document.getElementById("valDraftText").value,
      auto_rewrite: autoRewrite
    };
    const res = await fetch("/api/evaluate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const d = await res.json();
    if (autoRewrite && d.rewritten) {
      document.getElementById("valDraftText").value = d.final_copy;
    }
    renderActiveAuditViews(d);
    await refreshAll();
    showToast(autoRewrite && d.rewritten ? `Rewrote ${d.piece_id}: similarity ${d.before_similarity} -> ${d.after_similarity}` : `Audited ${d.piece_id}: ${d.after_claim_status}`);
  } finally {
    setLoading(false);
  }
}

function syncHitlSelection() {
  const id = document.getElementById("hitlSelect").value;
  const item = STATE.calendar_db.find(c => c.content_id === id);
  if (!item) return;
  document.getElementById("hitlPiecePreview").innerHTML = `
    <div>${scoreBadge(item.claim_status)} ${scoreBadge(item.originality_status)} ${scoreBadge(item.approval_status)} <span class="mono">SIM: ${item.similarity_score}</span></div>
    <p style="margin:8px 0 0;font-size:12.5px;line-height:1.45">${esc(item.final_content)}</p>`;
}

async function submitApproval(decision) {
  const payload = {
    content_id: document.getElementById("hitlSelect").value,
    decision: decision,
    manager_name: document.getElementById("hitlManager").value,
    notes: document.getElementById("hitlNotes").value
  };
  const res = await fetch("/api/approve", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const d = await res.json();
  const banner = document.getElementById("hitlOutcomeBanner");
  if (d.error) {
    banner.innerHTML = `<div class="orig-panel flagged">${badge("BLOCKED", "flagged")} ${esc(d.error)}</div>`;
    showToast("Approval blocked by validation gate.");
    return;
  }
  banner.innerHTML = `<div class="orig-panel clean">${scoreBadge(d.item.approval_status)} <b>Saved to SQLite!</b><br/><span class="mono">${esc(d.item.disclosure)}</span></div>`;
  await refreshAll();
  showToast(`${d.item.content_id} marked ${d.item.approval_status} in SQLite.`);
}

function toggleReducedMotion() {
  document.body.classList.toggle("reduced-motion");
  showToast("Reduced motion preference toggled.");
}

async function refreshAll() {
  const res = await fetch("/api/bootstrap");
  STATE = await res.json();
  populateSelects();
  renderAllScreens();
}

(async () => {
  buildNav();
  await refreshAll();
  loadWorkspacePiece("PC-03");
  await evaluateWorkspace(false);
})();
</script>
</body>
</html>
"""


class DemoHandler(BaseHTTPRequestHandler):
    def _send_json(self, data: object, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif parsed.path == "/api/bootstrap":
            with open(os.path.join(PROMPTS_DIR, "prompt_templates.json"), "r", encoding="utf-8") as f:
                prompt_lib = json.load(f)
            with open(os.path.join(RES_DIR, "tool_comparison_reference.csv"), "r", encoding="utf-8") as f:
                tool_comp = list(csv.DictReader(f))
            with open(os.path.join(RES_DIR, "similarity_audit_20.csv"), "r", encoding="utf-8") as f:
                sim_20 = list(csv.DictReader(f))
            with open(os.path.join(RES_DIR, "hallucination_log.csv"), "r", encoding="utf-8") as f:
                hallucinations = list(csv.DictReader(f))
            voice_profile = PIPELINE.stage1_voice_profile()
            self._send_json(
                {
                    "provider_mode": PIPELINE.provider.provider_mode,
                    "provider_model": PIPELINE.provider.model_name,
                    "db_path": PIPELINE.db.db_path,
                    "brand_brief": PIPELINE.brand_brief,
                    "voice_profile": voice_profile,
                    "sample_posts": PIPELINE.sample_posts,
                    "publications": PIPELINE.publications,
                    "existing_corpus": PIPELINE.existing_corpus,
                    "pieces_20": PIPELINE.pieces_20,
                    "test_cases_30": PIPELINE.test_cases_30,
                    "similarity_audit_20": sim_20,
                    "hallucination_log": hallucinations,
                    "calendar_db": PIPELINE.db.list_content_calendar(),
                    "test_cases_db": PIPELINE.db.list_test_cases(),
                    "reliability_db": PIPELINE.db.list_reliability_runs(),
                    "rewriting_history": PIPELINE.db.list_rewriting_history(),
                    "audit_history": PIPELINE.db.list_audit_history(),
                    "tool_comparison": tool_comp,
                    "prompt_library": prompt_lib,
                }
            )
        else:
            self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))

        if parsed.path == "/api/generate":
            try:
                res = PIPELINE.generate_and_evaluate_piece(
                    piece_id=body.get("piece_id", "LIVE-01"),
                    topic=body.get("topic", "Morning tide at Fort Kochi"),
                    publication_name=body.get("publication", "Malabar Wanderer"),
                    tour_id=body.get("tour_id", "TOUR-01"),
                    content_type=body.get("content_type", "Print & Digital Feature"),
                    auto_rewrite=bool(body.get("auto_rewrite", False)),
                )
                self._send_json(res)
            except ProviderError as exc:
                self._send_json({"error": f"{exc.code}: {exc.message}"}, status=502)
            except Exception as exc:  # noqa: BLE001
                self._send_json({"error": str(exc)}, status=400)
        elif parsed.path == "/api/evaluate":
            res = PIPELINE.evaluate_single_piece(
                piece_id=body.get("piece_id", "CUSTOM"),
                text=body.get("text", ""),
                publication=body.get("publication", "Malabar Wanderer"),
                tour_id=body.get("tour_id", "TOUR-01"),
                topic=body.get("topic", "Custom Draft"),
                content_type=body.get("content_type", "Regional Travel Article"),
                auto_rewrite=bool(body.get("auto_rewrite", False)),
                persist=True,
            )
            self._send_json(res)
        elif parsed.path == "/api/approve":
            try:
                pending_disc = PIPELINE.brand_brief.get(
                    "pending_disclosure_line",
                    "AI-assisted draft: Generated with AI assistance; pending human editorial review.",
                )
                approved_disc = PIPELINE.brand_brief.get(
                    "approved_disclosure_line",
                    PIPELINE.brand_brief["mandatory_disclosure_line"],
                )
                item = PIPELINE.db.update_manager_decision(
                    content_id=body["content_id"],
                    decision=body["decision"],
                    manager_name=body.get("manager_name", "MediaMint Editorial Manager"),
                    notes=body.get("notes", ""),
                    pending_disclosure=pending_disc,
                    approved_disclosure=approved_disc,
                )
                self._send_json({"item": item})
            except (KeyError, ValueError) as exc:
                self._send_json({"error": str(exc)}, status=400)
        else:
            self._send_json({"error": "Not found"}, status=404)

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer((host, port), DemoHandler)
    print(f"MediaMint Case Study 120 Live Demo running at http://{host}:{port} (local: http://127.0.0.1:{port})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping demo server.")


if __name__ == "__main__":
    main()
