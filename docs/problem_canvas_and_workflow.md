# Problem Canvas & 4-Stage Workflow Map (Case Study 120 — Variant E)

## 1. Problem Canvas

| Canvas Dimension | Specification for MediaMint (Kochi) — Variant E |
|---|---|
| **User** | Junior AI Solutions Engineer, Copywriters, and Editorial Managers at MediaMint (Kochi) producing travel content for 4 regional publications (*Malabar Wanderer*, *Kochi Harbour Gazette*, *Deccan Coastlines*, *Travancore Dispatch*). |
| **Input** | Verified client Brand Brief (`SpiceCoast Journeys`, Fort Kochi), 3 approved sample posts, target publication format specs, topic calendar angles, and an archive/slogan corpus (`EXT-01..EXT-05`, `SLOGAN-01`) for originality screening. |
| **Output** | Publication-ready regional travel articles (`20` pieces) passing factual claim checks, originality thresholds, and carrying the verbatim AI-assistance disclosure line, packaged with similarity-audit logs and a content calendar sheet. |
| **Pain Point** | High-volume manual drafting causes inconsistent brand voice across 4 publications, unverified travel claims (e.g., wrong INR prices/capacities), accidental reuse of existing regional articles or competitor slogans, and missing AI disclosure lines. |
| **Success Measure** | 100% of published pieces pass JSON schema contracts, cite exact Brand Brief logistics, score below copying-risk thresholds (`composite < 0.35`, 5-gram containment `< 0.12`, longest shared span `< 7` non-entity words), include verbatim disclosure, and achieve `30/30` agreement on synthetic audit cases. |
| **Risk** | Publishing fabricated claims (discounts, awards, wildlife guarantees), copyright infringement from copied travel text/slogans, cultural stereotyping of Kochi communities, or pasting client secrets/PII into free-tier AI web tools. |

---

## 2. Four-Stage Workflow & Checkpoints

See visual flowchart in [workflow_diagram.png](file:///Users/atharva/Downloads/panvel%20festival%20/Case_Study_120_MediaMint/figures/workflow_diagram.png) and Mermaid source in [workflow.mmd](file:///Users/atharva/Downloads/panvel%20festival%20/Case_Study_120_MediaMint/docs/workflow.mmd).

### Stage-by-Stage Justification

1. **Stage 1 — Brand Brief & 3 Sample Posts (`P1_AnalyzeBrandVoice`):**  
   *Why:* Extracting tone descriptors, opening patterns, and negative constraints from the 3 approved exemplars into a validated JSON voice profile prevents writers and LLMs from drifting into generic travel-brochure clichés across the 4 regional publications.
2. **Stage 2 — Generate in Brand Style & Format (`P2_DraftTravelArticle`):**  
   *Why:* Parameterizing `[PUBLICATION_NAME]`, `[TARGET_WORD_MIN/MAX]`, and `[VERIFIED_TOUR_JSON]` separates editorial style from ground-truth logistics so every piece matches its target publication's length and format while preserving verified INR pricing and guest caps.
3. **Stage 3 — Fact, Originality & Licence Checks (`P3_CheckClaimsAndOriginality` + `P4_RewriteFlaggedText`):**  
   *Why:* Generating copy and auditing it in separate steps avoids "self-grading blind spots." Automated checks detect contradicted prices/caps, banned claims, unverifiable external rankings/statistics, and copied spans (`>= 7` words or protected slogans). Any flagged piece enters `P4` to document the matched span and structurally rewrite it before re-entering Stage 3.
4. **Stage 4 — Approved Content with Disclosure (`P5_FinalizeWithDisclosure` + Human Checkpoint):**  
   *Why:* Automating disclosure formatting guarantees transparency, while locking `human_approval_status` to `PENDING_MANAGER_REVIEW` enforces **Human-in-the-Loop (HITL)** accountability before publication.

### Human Checkpoint Justification

- **Checkpoint 1 (Stage 3 Fact/Unverifiable Escalation):** Whenever `P3` marks a claim `Wrong` or `Unverifiable` (e.g., an external ranking or ferry schedule not in the Brand Brief), an editor must verify or remove the claim rather than letting an LLM invent a plausible justification.
- **Checkpoint 2 (Stage 4 Manager Final Approval — HITL):** A MediaMint editorial manager performs final sign-off on tone, cultural sensitivity toward Kochi/Kumbalanghi/Vypin communities, licence clearance, and disclosure placement before moving any row on `content_calendar.csv` to published status.
