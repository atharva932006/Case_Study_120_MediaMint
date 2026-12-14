"""Interactive Free-Tier Tool Comparison Runner (Google AI Studio / Gemini vs ChatGPT Free Tier)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from src.pipeline import MediaMintPipeline  # noqa: E402
from src.rewriter_gate import validate_stage_contract  # noqa: E402


DATA_DIR = os.path.join(BASE_DIR, "data")
PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")
RES_DIR = os.path.join(BASE_DIR, "results")


def build_sample_p2_prompt(pipeline: MediaMintPipeline, publication_name: str, tour_id: str, angle: str) -> str:
    """Render a ready-to-paste P2 prompt from prompt_templates.json using synthetic brand data."""
    with open(os.path.join(PROMPTS_DIR, "prompt_templates.json"), "r", encoding="utf-8") as f:
        templates = json.load(f)
    p2 = next(p for p in templates["prompts"] if p["prompt_id"] == "P2_DraftTravelArticle")
    pub = next(p for p in pipeline.publications if p["name"] == publication_name)
    tour = next(t for t in pipeline.brand_brief["verified_tours"] if t["id"] == tour_id)
    voice = pipeline.stage1_voice_profile()

    blocks = p2["six_blocks"]
    rendered = (
        f"ROLE: {blocks['role']}\n"
        f"CONTEXT: {blocks['context']}\n"
        f"TASK: {blocks['task']}\n"
        f"CONSTRAINTS:\n- " + "\n- ".join(blocks["constraints"]) + "\n"
        f"FORMAT: {blocks['format']}\n"
    )
    replacements = {
        "[BRAND_NAME]": pipeline.brand_brief["brand_name"],
        "[PUBLICATION_NAME]": pub["name"],
        "[PUBLICATION_FORMAT]": pub["format"],
        "[TARGET_WORD_MIN]": str(pub["target_word_count"][0]),
        "[TARGET_WORD_MAX]": str(pub["target_word_count"][1]),
        "[VOICE_PROFILE_JSON]": json.dumps(voice, ensure_ascii=False),
        "[VERIFIED_TOUR_JSON]": json.dumps(tour, ensure_ascii=False),
        "[TOPIC_ANGLE]": angle,
        "[DISCLOSURE_LINE]": pipeline.brand_brief["mandatory_disclosure_line"],
    }
    for k, v in replacements.items():
        rendered = rendered.replace(k, v)
    return rendered


def call_gemini_free_tier(prompt_text: str, model: str = "gemini-2.5-flash") -> tuple[str, float]:
    """Call Google Gemini API using GEMINI_API_KEY from environment (never persisted)."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set. Export it in your shell or use --mode interactive.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return text, elapsed_ms


def evaluate_tool_response(
    pipeline: MediaMintPipeline,
    tool_name: str,
    raw_output: str,
    latency_ms: float,
    tour_id: str,
    publication: str,
) -> dict:
    """Score a tool's raw JSON response through P2 contract + P3 similarity & claim gates."""
    json_valid = False
    contract_ok = False
    body_text = raw_output
    try:
        parsed = json.loads(raw_output)
        json_valid = True
        contract_ok, _ = validate_stage_contract("P2", parsed)
        if isinstance(parsed.get("body"), str):
            body_text = parsed["body"]
    except json.JSONDecodeError:
        pass

    audit = pipeline.evaluate_single_piece(
        piece_id=f"LIVE-{tool_name}",
        text=body_text,
        publication=publication,
        tour_id=tour_id,
        auto_rewrite=False,
    )
    return {
        "tool_name": tool_name,
        "publication": publication,
        "tour_id": tour_id,
        "latency_ms": latency_ms,
        "json_valid": json_valid,
        "p2_contract_ok": contract_ok,
        "claim_status": audit["before_claim_status"],
        "similarity_score": audit["before_similarity"],
        "flagged_for_copying": audit["flagged_for_copying"],
        "disclosure_verified": audit["disclosure_verified"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Live free-tier tool comparison & 10-run harness")
    parser.add_argument("--mode", choices=["print-prompt", "gemini-api", "interactive"], default="print-prompt")
    parser.add_argument("--runs", type=int, default=1, help="Number of runs (use 10 for live 10-run reliability)")
    args = parser.parse_args()

    pipeline = MediaMintPipeline(DATA_DIR)
    prompt_text = build_sample_p2_prompt(
        pipeline,
        publication_name="Malabar Wanderer",
        tour_id="TOUR-01",
        angle="Morning pepper auctions and quiet tide along Fort Kochi nets",
    )

    if args.mode == "print-prompt":
        print("=== Ready-to-Paste P2 Prompt (Safe Synthetic Data) ===\n")
        print(prompt_text)
        print("\nTip: Paste into Google AI Studio & ChatGPT Free Tier (Temporary Chat), then run with --mode interactive to score outputs.")
        return

    rows = []
    if args.mode == "gemini-api":
        for i in range(1, args.runs + 1):
            try:
                raw, lat = call_gemini_free_tier(prompt_text)
                row = evaluate_tool_response(pipeline, f"Gemini_Free_Run_{i}", raw, lat, "TOUR-01", "Malabar Wanderer")
                rows.append(row)
                print(f"Run {i}: JSON={row['json_valid']} | Claim={row['claim_status']} | Sim={row['similarity_score']} | {lat} ms")
            except (urllib.error.URLError, RuntimeError, KeyError) as exc:
                print(f"Run {i} stopped: {exc}")
                break
    elif args.mode == "interactive":
        print("=== Prompt to test in both tools ===\n")
        print(prompt_text)
        for tool in ["Google_AI_Studio_Free", "ChatGPT_Free_GPT4o_mini"]:
            print(f"\nPaste raw output from {tool} (end with a single line containing END):")
            lines = []
            while True:
                line = input()
                if line.strip() == "END":
                    break
                lines.append(line)
            lat_str = input(f"Observed approximate response time in ms for {tool} (e.g. 1800): ").strip() or "0"
            row = evaluate_tool_response(
                pipeline,
                tool,
                "\n".join(lines),
                float(lat_str),
                "TOUR-01",
                "Malabar Wanderer",
            )
            rows.append(row)

    if rows:
        out_path = os.path.join(RES_DIR, "tool_comparison_live.csv")
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nSaved live comparison results to {out_path}")


if __name__ == "__main__":
    main()
