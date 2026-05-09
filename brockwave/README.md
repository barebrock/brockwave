# Brockwave Digital — AI Automation Assessment Pipeline

Consulting framework to evaluate SMBs and identify the highest-impact AI automation opportunities.

## Structure

```
brockwave/
├── README.md                 # This file
├── assessment/
│   ├── questionnaire.yaml    # Structured intake questions
│   └── scoring-rubric.yaml   # Scoring weights and thresholds
├── engine/
│   └── scorer.py             # Analysis engine (scores & ranks opportunities)
├── templates/
│   └── report.md             # Client-facing report template
└── outputs/                  # Generated reports go here
```

## How It Works

1. **Discovery Call** — Walk through the questionnaire (or have client self-complete)
2. **Run Scorer** — Feed responses into the scoring engine
3. **Generate Report** — Output a prioritized, actionable automation roadmap
4. **Present & Plan** — Use the report as the basis for a proposal

## Quick Start

```bash
cd /root/.openclaw/workspace/brockwave
python3 engine/scorer.py --input <assessment-file> --output outputs/<client-name>.md
```
