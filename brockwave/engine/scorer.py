#!/usr/bin/env python3
"""
Brockwave Digital — AI Automation Assessment Scoring Engine

Takes a completed assessment (YAML) and produces a scored, prioritized
client report with implementation roadmap.

Usage:
    python3 scorer.py --input assessment-completed.yaml --output outputs/client-report.md
"""

import argparse
import sys
import os
from datetime import datetime

try:
    import yaml
except ImportError:
    print("PyYAML not installed. Run: pip install pyyaml")
    sys.exit(1)


# ── SCORING CONFIG ──────────────────────────────────────────────
WEIGHTS = {"impact": 0.35, "feasibility": 0.25, "roi": 0.25, "urgency": 0.15}

TIERS = [
    ("Quick Win", 4.0, None, "1-4 weeks"),
    ("Strategic Play", 3.0, 4.0, "1-3 months"),
    ("Incremental Improvement", 2.5, 3.0, "2-6 weeks"),
    ("Explore Later", 0.0, 2.5, "6+ months"),
]


def composite_score(opp):
    """Calculate weighted composite score for an opportunity."""
    return sum(
        opp.get(d, 3) * w for d, w in WEIGHTS.items()
    )


def tier_label(score):
    """Return the tier name and timeline for a given score."""
    for name, lo, hi, timeline in TIERS:
        if hi is None and score >= lo:
            return name, timeline
        if hi is not None and lo <= score < hi:
            return name, timeline
    return "Explore Later", "6+ months"


def assess_readiness(data):
    """Derive a readiness score and notes from company profile + constraints."""
    notes = []
    base = 3.0  # neutral starting point

    profile = data.get("company_profile", {})
    constraints = data.get("constraints", {})
    tech = data.get("tech_stack", {})

    tech_comfort = profile.get("tech_comfort_level", 3)
    if tech_comfort >= 4:
        base += 0.3
        notes.append("✅ Tech-forward leadership")
    elif tech_comfort <= 2:
        base -= 0.3
        notes.append("⚠️ Low tech comfort — plan for extra change management")

    cloud_pct = tech.get("cloud_based_pct", 0)
    if isinstance(cloud_pct, (int, float)) and cloud_pct >= 60:
        base += 0.2
        notes.append("✅ Majority cloud-based systems")

    if tech.get("has_api_integrations") == "yes":
        base += 0.2
        notes.append("✅ API integrations already in place")

    if tech.get("data_silos") == "yes":
        base -= 0.3
        notes.append("⚠️ Data silos detected — integration layer needed")

    change_resistance = constraints.get("change_resistance_level", 3)
    if isinstance(change_resistance, (int, float)) and change_resistance > 3:
        penalty = (change_resistance - 3) * 0.2
        base -= penalty
        notes.append(f"⚠️ Change resistance level {change_resistance}/5")

    compliance = constraints.get("regulatory_compliance", "none")
    if compliance and compliance != "none" and compliance != ["none"]:
        base -= 0.3
        notes.append(f"⚠️ Compliance requirements ({compliance}) — adds complexity")

    readiness = max(1.0, min(5.0, base))
    return readiness, notes


def generate_report(data, output_path):
    """Generate the full client-facing markdown report."""
    profile = data.get("company_profile", {})
    pain = data.get("pain_points", {})
    catalog = data.get("opportunities_catalog", {})
    constraints = data.get("constraints", {})
    tech = data.get("tech_stack", {})
    readiness, readiness_notes = assess_readiness(data)

    # Score and rank opportunities
    scored = []
    for name, opp in catalog.items():
        if not isinstance(opp, dict):
            continue
        score = composite_score(opp)
        tier, timeline = tier_label(score)
        scored.append({
            "name": name,
            "score": round(score, 2),
            "tier": tier,
            "timeline": timeline,
            "impact": opp.get("impact", 3),
            "feasibility": opp.get("feasibility", 3),
            "roi": opp.get("roi", 3),
            "urgency": opp.get("urgency", 3),
            "notes": opp.get("notes", ""),
        })

    scored.sort(key=lambda x: x["score"], reverse=True)

    # Group by tier
    tiers_grouped = {}
    for s in scored:
        tiers_grouped.setdefault(s["tier"], []).append(s)

    # ── BUILD REPORT ──
    company = profile.get("company_name", "Client Company")
    date_str = datetime.now().strftime("%B %d, %Y")

    lines = []
    lines.append(f"# AI Automation Assessment Report")
    lines.append(f"")
    lines.append(f"**Prepared for:** {company}")
    lines.append(f"**Prepared by:** Brockwave Digital")
    lines.append(f"**Date:** {date_str}")
    lines.append(f"**Industry:** {profile.get('industry', 'N/A')}")
    lines.append(f"**Company Size:** {profile.get('employee_count', 'N/A')} employees")
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")

    # Executive Summary
    lines.append(f"## Executive Summary")
    lines.append(f"")
    quick_wins = len(tiers_grouped.get("Quick Win", []))
    strategic = len(tiers_grouped.get("Strategic Play", []))
    top_score = scored[0]["score"] if scored else 0
    top_name = scored[0]["name"] if scored else "N/A"

    lines.append(f"{company} has **{len(scored)} identified automation opportunities** across their operations.")
    lines.append(f"")
    lines.append(f"- **{quick_wins} Quick Wins** — high impact, fast implementation (1-4 weeks)")
    lines.append(f"- **{strategic} Strategic Plays** — significant impact, 1-3 month implementation")
    lines.append(f"")
    lines.append(f"**Top priority:** {top_name.replace('_', ' ').title()} (score: {top_score}/5.0)")
    lines.append(f"")
    lines.append(f"**Overall Readiness:** {readiness:.1f}/5.0")
    for note in readiness_notes:
        lines.append(f"- {note}")
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")

    # Opportunity Matrix
    lines.append(f"## Opportunity Matrix")
    lines.append(f"")
    lines.append(f"| Opportunity | Score | Tier | Timeline | Impact | Feasibility | ROI | Urgency |")
    lines.append(f"|---|---|---|---|---|---|---|---|")
    for s in scored:
        name_display = s["name"].replace("_", " ").title()
        lines.append(
            f"| {name_display} | {s['score']} | {s['tier']} | {s['timeline']} "
            f"| {s['impact']}/5 | {s['feasibility']}/5 | {s['roi']}/5 | {s['urgency']}/5 |"
        )
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")

    # Prioritized Recommendations by Tier
    for tier_name in ["Quick Win", "Strategic Play", "Incremental Improvement", "Explore Later"]:
        items = tiers_grouped.get(tier_name, [])
        if not items:
            continue

        lines.append(f"## {tier_name}s")
        lines.append(f"")
        for item in items:
            name_display = item["name"].replace("_", " ").title()
            lines.append(f"### {name_display}")
            lines.append(f"")
            lines.append(f"- **Score:** {item['score']}/5.0")
            lines.append(f"- **Timeline:** {item['timeline']}")
            lines.append(f"- **Impact:** {item['impact']}/5 | **Feasibility:** {item['feasibility']}/5 | **ROI:** {item['roi']}/5 | **Urgency:** {item['urgency']}/5")
            if item["notes"]:
                lines.append(f"- **Notes:** {item['notes']}")
            lines.append(f"")
        lines.append(f"---")
        lines.append(f"")

    # Implementation Roadmap
    lines.append(f"## Recommended Implementation Roadmap")
    lines.append(f"")

    quick_wins_list = tiers_grouped.get("Quick Win", [])
    strategic_list = tiers_grouped.get("Strategic Play", [])
    incremental_list = tiers_grouped.get("Incremental Improvement", [])

    if quick_wins_list:
        lines.append(f"### Phase 1: Quick Wins (Weeks 1-4)")
        lines.append(f"")
        lines.append(f"Build momentum with fast, high-impact implementations:")
        lines.append(f"")
        for i, item in enumerate(quick_wins_list, 1):
            name_display = item["name"].replace("_", " ").title()
            lines.append(f"{i}. **{name_display}** (score: {item['score']})")
        lines.append(f"")

    if strategic_list:
        lines.append(f"### Phase 2: Strategic Plays (Months 2-3)")
        lines.append(f"")
        lines.append(f"Tackle higher-effort, high-reward opportunities:")
        lines.append(f"")
        for i, item in enumerate(strategic_list, 1):
            name_display = item["name"].replace("_", " ").title()
            lines.append(f"{i}. **{name_display}** (score: {item['score']})")
        lines.append(f"")

    remaining = incremental_list + tiers_grouped.get("Explore Later", [])
    if remaining:
        lines.append(f"### Phase 3: Later Opportunities (Months 4+)")
        lines.append(f"")
        lines.append(f"Address after foundational automations are in place:")
        lines.append(f"")
        for i, item in enumerate(remaining, 1):
            name_display = item["name"].replace("_", " ").title()
            lines.append(f"{i}. **{name_display}** (score: {item['score']}) — {item['tier']}")
        lines.append(f"")

    lines.append(f"---")
    lines.append(f"")

    # Investment Summary (estimated)
    lines.append(f"## Investment Summary")
    lines.append(f"")
    lines.append(f"| Phase | Opportunity Count | Est. Timeline | Est. Investment Range |")
    lines.append(f"|---|---|---|---|")
    if quick_wins_list:
        lines.append(f"| Quick Wins | {len(quick_wins_list)} | 1-4 weeks | $2k - $8k |")
    if strategic_list:
        lines.append(f"| Strategic Plays | {len(strategic_list)} | 1-3 months | $5k - $20k |")
    if remaining:
        lines.append(f"| Later | {len(remaining)} | 4+ months | TBD after Phase 1-2 |")
    lines.append(f"")
    lines.append(f"*Estimates are preliminary and refined during scoping.*")
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")

    # Next Steps
    lines.append(f"## Next Steps")
    lines.append(f"")
    lines.append(f"1. **Review this report** and discuss priorities with your team")
    lines.append(f"2. **Select Phase 1 opportunities** — we'll scope detailed proposals")
    lines.append(f"3. **Kickoff first implementation** — typically 1-2 weeks from approval")
    lines.append(f"4. **Measure & iterate** — track ROI and expand to Phase 2")
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"*© {datetime.now().year} Brockwave Digital — Confidential*")

    # Write report
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w") as f:
        f.write("\n".join(lines))

    return scored, readiness


# ── CLI ─────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Brockwave Digital Assessment Scorer")
    parser.add_argument("--input", required=True, help="Path to completed assessment YAML")
    parser.add_argument("--output", required=True, help="Path for generated report (.md)")
    args = parser.parse_args()

    with open(args.input) as f:
        data = yaml.safe_load(f)

    scored, readiness = generate_report(data, args.output)

    print(f"\n✅ Report generated: {args.output}")
    print(f"   Readiness: {readiness:.1f}/5.0")
    print(f"   Opportunities scored: {len(scored)}")
    if scored:
        print(f"   Top priority: {scored[0]['name'].replace('_', ' ').title()} ({scored[0]['score']}/5.0)")


if __name__ == "__main__":
    main()
