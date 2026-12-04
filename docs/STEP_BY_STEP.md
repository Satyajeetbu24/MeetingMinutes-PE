# Step-by-step plan (about 4.5 hours, working alone)

| When | Step | Output |
|---|---|---|
| 0:00 - 0:20 | 1. Setup and smoke test | Script runs on 1 transcript |
| 0:20 - 0:45 | 2. Read the data and prompts | You can explain every file (needed for viva) |
| 0:45 - 1:30 | 3. Run V1, V2, V3 and score | `results/summary.md` |
| 1:30 - 2:00 | 4. Error analysis, optional V4 | 3 failure cases written down |
| 2:00 - 3:15 | 5. Write the report | `report/REPORT.md` then Word/PDF |
| 3:15 - 3:45 | 6. Slides | 8-slide deck |
| 3:45 - 4:15 | 7. Video | 3-5 min screen recording |
| 4:15 - 4:35 | 8. GitHub and LinkedIn | Repo link, post published |

## 1. Setup (20 min)
1. Install Python 3.9+. No `pip install` is needed.
2. Get a free API key: Google AI Studio (Gemini) is the easiest. Set it as shown in README.md.
3. Smoke test: `python run_experiments.py --provider gemini --version v1 --only t01`. A file should appear in `outputs/v1/t01.txt`.
4. If you cannot get a key, use MANUAL MODE:
   - `python run_experiments.py --provider manual` creates ready-to-paste prompts in `manual_prompts/`.
   - Paste each prompt into a NEW chat of ONE chatbot (same model every time). Save its reply as `outputs/v1/t01.txt`, `outputs/v2/t01.txt` and so on.
   - For V3: save step 1 replies in `outputs/v3_step1/`. Run `python run_experiments.py --provider manual --version v3 --step 2`. Paste those prompts and save the replies in `outputs/v3/`.

## 2. Read everything (25 min)
- Open 3 transcripts and the matching entries in `data/answer_key.json`. Notice the traps: no owner (t03), no deadline (t04), reassigned tasks (t05), "maybe" talk that is not a commitment (t06), Hinglish (t07), noise and 6 items (t09), a meeting with zero action items (t10).
- Read the three prompts. Be able to say what V2 adds over V1 and what V3 adds over V2. (V2: role, rules, schema. V3: two worked examples plus a second "reviewer" prompt.)

## 3. Run and score (45 min)
```
python run_experiments.py --provider gemini      # runs v1, v2, v3 (40 calls)
python evaluate.py
```
Open `results/summary.md`. This table is your main result. Save the terminal screenshot too.

## 4. Error analysis (30 min)
1. Open `results/errors.md`. Pick the 3 most interesting failures (for example an invented owner, a wrong relative date, a "maybe" turned into a task).
2. For each: copy the transcript lines, the wrong output, the reason, and which prompt change fixes it.
3. Optional V4 (only if time): copy `prompts/v3_extract.txt` to `prompts/v4_extract.txt`, add one rule that targets your top failure, add `"v4": ["v4_extract.txt", "v3_verify.txt"]` to `PIPELINES` in `run_experiments.py`, rerun `--version v4`, then `python evaluate.py`. Report V4 honestly even if it is not better.

## 5. Report (75 min)
Open `report/REPORT.md`. Everything is written except the parts marked `[FILL]`. Paste in your real tables and failure cases, write the short discussion, fix the reference details (open each link and check it). Convert to Word or PDF (paste into Word, or use any Markdown-to-PDF tool). Ask me for a Word version once the results are in.

## 6. Slides (30 min)
Follow `docs/SLIDES_OUTLINE.md`: 8 slides, one chart or table from `results/`.

## 7. Video (30 min)
Follow `docs/VIDEO_SCRIPT.md`. Screen-record: the prompt files, one live run, the results table. 3-5 minutes for the final video. If a 90-150 second cut is needed for Milestone 2, use the short version in the same file.

## 8. GitHub and LinkedIn (20 min)
- Create a public repo `meeting-actions-pe`, upload this folder (include your real `outputs/` and `results/`; do not upload API keys).
- Fill the placeholders in `docs/LINKEDIN_POST.md` with your real numbers and post it.
- Put the repo, video and LinkedIn links in the report front page.

## Rules that protect your marks
- Never invent or edit results. The guidelines penalise fabricated evidence.
- Use one model and one temperature for all versions.
- Show failures too. Do not cherry-pick.
- Use only the made-up transcripts. No real names or private chats.
- Mention in the report that AI tools helped you build the project (the guidelines ask for AI-assisted work to be acknowledged), and that you reviewed and ran everything yourself.
