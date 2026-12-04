# MeetingMinutes-PE: Meeting Notes to Action Items (Prompt Engineering Study)

A small prompt engineering project. Goal: turn a meeting transcript into structured JSON with decisions, action items (task, owner, deadline) and open questions, then measure which prompt design works best.

Author: Satyajeet, B.Tech CSE, Bennett University
Model: gemini-3.5-flash-lite (Gemini API), temperature 0

## Test set

- 10 synthetic transcripts (`data/transcripts/`), 31 action items, 6 decisions
- Hand-written answer key (`data/answer_key.json`)
- Hard cases: reassigned task, "maybe" talk, task with no owner, Hinglish, empty meeting

## Prompt versions

| Version | Idea |
|---|---|
| V1 | One-line baseline |
| V2 | Exact JSON schema plus explicit rules |
| V3 | V2 plus 2 examples plus a reviewer step |
| V4 | V3 with a rule fix for unowned tasks |

## Results (strict scoring, 10 transcripts)

| Version | JSON valid | Item recall | Owner acc. | Deadline acc. | Strict item acc. | False items | Decision recall |
|---|---|---|---|---|---|---|---|
| V1 | 100% | 100% | 3.2% | 25.8% | 0.0% | 0 | 100% |
| V2 | 100% | 96.8% | 100% | 100% | 96.8% | 0 | 100% |
| V3 | 100% | 96.8% | 100% | 96.7% | 93.5% | 0 | 100% |
| V4 | 100% | 96.8% | 100% | 96.7% | 93.5% | 0 | 100% |
| V3 extract only* | 100% | 96.8% | 100% | 100% | 96.8% | 0 | 100% |
| V4 extract only* | 100% | 100% | 100% | 100% | 100% | 0 | 100% |

\*Post-hoc analysis of first-step outputs only, no new model calls. V1 scores 61.3% under lenient scoring (accepts other field names and dates inside text).

## Findings

1. An exact schema and explicit rules took strict accuracy from 0% to 96.8% (V1 to V2).
2. The reviewer step made correct results worse: it changed a correct deadline (t04) and removed a correct task (t07).
3. V4's rule change recovered the unowned task in t03, but V4 was tuned on the same 10 transcripts, so its 100% is optimistic.

## Limitations

Small synthetic test set, one model, one run per version (V4 three runs), output varies between runs even at temperature 0, V4 tuned on its own test set, keyword matching can miss a correct item worded differently.

## Run it

Set your own key in an environment variable. Never commit a key.

```bash
export GEMINI_API_KEY="your-key"
python3 run_experiments.py --provider gemini --version v1
python3 run_experiments.py --provider gemini --version all
python3 evaluate.py
```

Windows (PowerShell): `$env:GEMINI_API_KEY="your-key"`

## Files

- `prompts/` prompt templates (V1 to V4)
- `data/` transcripts and answer key
- `outputs/` raw model outputs per version
- `results/` scores, error logs, CSVs
- `report/REPORT.md` full report
- `backup/` V4 run 2 outputs (truncated reviewer reply on t04)
- `run_experiments.py`, `evaluate.py` scripts
