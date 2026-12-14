"""Generate Neo-Brutalist figures matching the global MediaMint design system."""

from __future__ import annotations

import csv
import os

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES_DIR = os.path.join(BASE_DIR, "results")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

# Global Neo-Brutalist Tokens
BG = "#F5F3ED"
INK = "#171717"
LIME = "#D7FF38"
COBALT = "#315BFF"
ORANGE = "#FF6B35"
RED = "#F04438"
SUCCESS = "#B9F227"
WHITE = "#FFFFFF"

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = INK
plt.rcParams["axes.linewidth"] = 1.6


def draw_workflow_diagram() -> None:
    """Draw the complete 4-stage Neo-Brutalist workflow diagram."""
    fig, ax = plt.subplots(figsize=(12.0, 6.0), dpi=220, facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 12.0)
    ax.set_ylim(-0.38, 5.85)
    ax.axis("off")

    def box(x, y, w, h, text, fc=WHITE, ec=INK, tc=INK, lw=2.0, ls="-"):
        # Hard offset shadow + sharp rectangular box (radius 0)
        shadow = patches.Rectangle((x + 0.06, y - 0.06), w, h, fc=INK, ec=INK, lw=0)
        ax.add_patch(shadow)
        rect = patches.Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, linestyle=ls)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7.9, fontweight="bold", color=tc)

    def diamond(cx, cy, w, h, text, fc=ORANGE, ec=INK, tc=INK):
        pts = np.array([[cx, cy + h / 2], [cx + w / 2, cy], [cx, cy - h / 2], [cx - w / 2, cy]])
        pts_sh = pts + np.array([0.05, -0.05])
        ax.add_patch(patches.Polygon(pts_sh, closed=True, fc=INK, ec=INK, lw=0))
        ax.add_patch(patches.Polygon(pts, closed=True, fc=fc, ec=ec, lw=2.0))
        ax.text(cx, cy, text, ha="center", va="center", fontsize=7.4, fontweight="bold", color=tc)

    def arrow(x1, y1, x2, y2, label="", lx=None, ly=None, color=INK):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.8))
        if label:
            ax.text(
                lx if lx is not None else (x1 + x2) / 2,
                ly if ly is not None else (y1 + y2) / 2 + 0.14,
                label,
                fontsize=7.1,
                fontweight="bold",
                color=color,
                ha="center",
                va="center",
                bbox=dict(boxstyle="square,pad=0.15", fc=BG, ec="none"),
            )

    ax.text(
        6.0, 5.55,
        "MEDIAMINT 4-STAGE CONTENT, ORIGINALITY & HITL WORKFLOW (VARIANT E)",
        ha="center", va="center", fontsize=11.0, fontweight="bold", color=INK,
    )

    # Main top row
    box(0.2, 4.05, 1.55, 0.78, "START\nBrand Brief +\n3 Sample Posts", fc=LIME)
    box(2.1, 4.05, 1.8, 0.78, "STAGE 1 (P1)\nBrand Voice\nAnalysis", fc=WHITE)
    box(4.25, 4.05, 1.8, 0.78, "STAGE 2 (P2)\nContent\nGeneration", fc=WHITE)
    box(6.4, 4.05, 1.95, 0.78, "STAGE 3 (P3)\nFact, Originality &\nLicence Checks", fc=COBALT, tc=WHITE)
    diamond(9.5, 4.44, 1.6, 1.0, "Valid &\nOriginal?", fc=ORANGE, tc=INK)

    arrow(1.82, 4.44, 2.06, 4.44)
    arrow(3.96, 4.44, 4.21, 4.44)
    arrow(6.11, 4.44, 6.36, 4.44)
    arrow(8.41, 4.44, 8.68, 4.44)

    # Middle row
    box(3.45, 2.15, 2.1, 0.78, "HUMAN REVIEW\nResolve Fact /\nUnverifiable Claim", fc=ORANGE, ls="--")
    box(6.25, 2.15, 2.25, 0.78, "P4 REWRITE GATE\nRewrite Flagged Text &\nLog Before/After", fc=RED, tc=WHITE)
    box(10.0, 2.15, 1.8, 0.78, "HUMAN APPROVAL\nManager Review\n(HITL Gate)", fc=COBALT, tc=WHITE, ls="--")

    arrow(9.5, 3.92, 9.5, 2.54, "FLAGGED (COPY)", lx=10.02, ly=3.25, color=RED)
    arrow(9.5, 2.54, 8.56, 2.54, color=RED)
    arrow(7.37, 2.98, 7.37, 4.00, "RE-CHECK", lx=6.88, ly=3.50, color=RED)

    arrow(7.37, 4.00, 5.61, 2.54, "WRONG / UNVERIF.", lx=5.65, ly=3.48, color=ORANGE)
    arrow(4.5, 2.98, 4.85, 4.00, "FIX BRIEF/TOPIC", lx=4.00, ly=3.52, color=INK)

    arrow(10.32, 4.44, 10.9, 4.44, "PASS", lx=10.65, ly=4.63, color=INK)
    ax.plot([10.9, 10.9], [4.44, 2.99], color=INK, lw=1.8)
    ax.annotate("", xy=(10.9, 2.99), xytext=(10.9, 3.2), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.8))

    # Bottom row
    diamond(6.8, 0.78, 1.5, 0.88, "Manager\nApproves?", fc=LIME, tc=INK)
    box(8.15, 0.39, 1.85, 0.78, "STAGE 4 (P5)\nApply Truthful\nAI Disclosure", fc=WHITE)
    box(10.35, 0.39, 1.45, 0.78, "END\nFinal Approved\nContent", fc=SUCCESS)

    arrow(10.0, 2.12, 7.56, 0.95)
    arrow(7.58, 0.78, 8.11, 0.78, "YES", lx=7.84, ly=0.96, color=INK)
    arrow(10.06, 0.78, 10.30, 0.78)

    # Clean reject rework loop at x=4.08
    arrow(6.03, 0.78, 4.08, 0.78, "REJECTED -> REWORK", lx=5.05, ly=0.96, color=COBALT)
    ax.plot([4.08, 4.08], [0.78, 4.44], color=COBALT, lw=1.8, linestyle=":")
    ax.annotate("", xy=(4.21, 4.44), xytext=(4.08, 4.44), arrowprops=dict(arrowstyle="-|>", color=COBALT, lw=1.8))

    ax.text(
        6.0, -0.20,
        "LEGEND:  LIME = START / DECISION   |   COBALT = AUDIT / HITL   |   RED = FLAGGED REWRITE   |   ORANGE = ESCALATION   |   GREEN = APPROVED END",
        ha="center", va="center", fontsize=7.2, fontweight="bold", color=INK,
    )

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "workflow_diagram.png"), bbox_inches="tight", dpi=220, facecolor=BG)
    plt.close()


def draw_similarity_chart() -> None:
    """Plot Before vs After similarity across all 20 pieces in Neo-Brutalist style."""
    rows = list(csv.DictReader(open(os.path.join(RES_DIR, "similarity_audit_20.csv"), "r", encoding="utf-8")))
    ids = [r["piece_id"] for r in rows]
    before = [float(r["before_similarity"]) for r in rows]
    after = [float(r["after_similarity"]) for r in rows]
    flagged = [r["flagged_for_copying"] == "True" for r in rows]

    x = np.arange(len(ids))
    w = 0.38

    fig, ax = plt.subplots(figsize=(10.5, 3.8), dpi=220, facecolor=BG)
    ax.set_facecolor(WHITE)
    colors_before = [RED if fl else "#A3A3A3" for fl in flagged]
    ax.bar(x - w / 2, before, width=w, color=colors_before, edgecolor=INK, linewidth=1.1, label="Before Rewrite (Red = Flagged Copying Risk)")
    ax.bar(x + w / 2, after, width=w, color=SUCCESS, edgecolor=INK, linewidth=1.1, label="After P4 Rewrite & Re-Check")

    ax.axhline(0.35, color=ORANGE, linestyle="--", linewidth=1.8, label="Composite Similarity Gate (0.35)")
    ax.set_xticks(x)
    ax.set_xticklabels(ids, rotation=45, ha="right", fontsize=8, fontweight="bold", color=INK)
    ax.set_ylabel("Composite Similarity Score", fontsize=9, fontweight="bold", color=INK)
    ax.set_ylim(0, 1.18)
    ax.set_title("WHICH PIECES RISK COPYING EXISTING TEXT? (BEFORE VS. AFTER P4 REWRITE)",
                 fontsize=10.2, fontweight="bold", color=INK, pad=24)
    ax.grid(axis="y", linestyle=":", color=INK, alpha=0.25)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.11), ncol=3, fontsize=7.6, frameon=True, facecolor=WHITE, edgecolor=INK)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "similarity_before_after.png"), bbox_inches="tight", dpi=220, facecolor=BG)
    plt.close()


def draw_evaluation_summary() -> None:
    """Plot 30-case validation distribution and illustrative productivity comparison."""
    counts = {"Correct": 0, "Wrong": 0, "Partly correct": 0, "Unverifiable": 0}
    with open(os.path.join(RES_DIR, "audit_table_30.csv"), "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            counts[r["actual_result"]] = counts.get(r["actual_result"], 0) + 1

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.6), dpi=220, facecolor=BG)
    ax1.set_facecolor(WHITE)
    ax2.set_facecolor(WHITE)

    labels = list(counts.keys())
    vals = list(counts.values())
    colors = [SUCCESS, RED, ORANGE, COBALT]
    bars = ax1.bar(labels, vals, color=colors, edgecolor=INK, linewidth=1.4, width=0.55)
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.35, str(v), ha="center", va="bottom", fontsize=9, fontweight="bold", color=INK)
    ax1.set_ylim(0, 15)
    ax1.set_ylabel("Test Cases (n = 30)", fontsize=9, fontweight="bold", color=INK)
    ax1.set_title("30-CASE VALIDATION BREAKDOWN", fontsize=9.8, fontweight="bold", color=INK)
    ax1.grid(axis="y", linestyle=":", color=INK, alpha=0.25)

    stages = ["Drafting\n(20 pieces)", "Fact & Similarity\nChecks", "Rewrite &\nDisclosure"]
    manual_mins = [500, 240, 140]
    ai_mins = [90, 45, 55]
    y_pos = np.arange(len(stages))
    h = 0.34
    ax2.barh(y_pos + h / 2, manual_mins, height=h, color="#A3A3A3", edgecolor=INK, linewidth=1.2, label="Illustrative Manual (880 min)")
    ax2.barh(y_pos - h / 2, ai_mins, height=h, color=COBALT, edgecolor=INK, linewidth=1.2, label="Illustrative AI + HITL (190 min)")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(stages, fontsize=8.5, fontweight="bold", color=INK)
    ax2.set_xlabel("Minutes per 20-Piece Batch (Illustrative)", fontsize=9, fontweight="bold", color=INK)
    ax2.set_title("BATCH EFFORT: MANUAL VS. AI + HITL (ILLUSTRATIVE)", fontsize=9.8, fontweight="bold", color=INK)
    ax2.grid(axis="x", linestyle=":", color=INK, alpha=0.25)
    ax2.legend(loc="lower right", fontsize=7.5, frameon=True, facecolor=WHITE, edgecolor=INK)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "evaluation_summary.png"), bbox_inches="tight", dpi=220, facecolor=BG)
    plt.close()


if __name__ == "__main__":
    draw_workflow_diagram()
    draw_similarity_chart()
    draw_evaluation_summary()
    print(f"Generated Neo-Brutalist figures in {FIG_DIR}")
