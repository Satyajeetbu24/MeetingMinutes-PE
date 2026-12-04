# Prompt log (copy into Appendix A of the report)

Model: [FILL model name]    Temperature: 0    Date of runs: [FILL]

| Version | File | What changed | Why | Result (from results/summary.md) |
|---|---|---|---|---|
| V1 | prompts/v1_baseline.txt | One-line baseline: "extract action items and decisions as JSON" | Starting point, no rules | [FILL] |
| V2 | prompts/v2_structured.txt | Added role, definitions, 7 rules, exact JSON schema, ISO dates, null rules | V1 output format and owners/dates were unreliable | [FILL] |
| V3 | prompts/v3_extract.txt + v3_verify.txt | Added 2 worked examples, then a second "reviewer" prompt that checks the draft against the transcript | Reduce invented items and wrong owners | [FILL] |
| V4 (optional) | prompts/v4_extract.txt | [FILL one targeted rule] | [FILL top failure it fixes] | [FILL] |

## Failure cases
| # | Version | Transcript | What went wrong | Cause | Fix tried |
|---|---|---|---|---|---|
| 1 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |
| 2 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |
| 3 | [FILL] | [FILL] | [FILL] | [FILL] | [FILL] |

## Contribution log (individual project)
| Date | Task | Evidence |
|---|---|---|
| [FILL] | Problem definition, test data and answer key | data/ |
| [FILL] | Prompt design and iterations | prompts/ |
| [FILL] | Experiments and evaluation | outputs/, results/ |
| [FILL] | Report, slides, video, LinkedIn post | report/, docs/ |
