# MeetingMinutes-PE: A Prompt Workflow for Turning Meeting Transcripts into Structured Action Items

**Course:** Prompt Engineering, B.Tech 5th Semester, Bennett University
**Problem Pool ID:** C12 (Meeting notes to action items)
**Author:** Satyajeet, Registration No. S24CSEU2429 (individual project)
**Links:** GitHub https://github.com/Satyajeetbu24/MeetingMinutes-PE | YouTube [FILL] | LinkedIn [FILL]

## Declaration
I declare that this project is my own work. External tools, models and sources are acknowledged in the References. AI tools were used to help build the project (test data, scripts and report drafts); I reviewed all content, ran all experiments myself, and the reported results come from my own runs. [FILL: add the faculty-prescribed declaration/certificate text if the LMS requires one]

## Abstract
Meetings in student clubs and project teams often end without a clear record of who must do what by when. This project designs and evaluates a prompt-engineering workflow that converts a meeting transcript into structured JSON containing decisions, action items (task, owner, deadline) and open questions. Four prompt versions were compared on a hand-labelled test set of 10 synthetic transcripts with 31 action items and 6 decisions: a one-line baseline (V1), a rule-and-schema prompt (V2), a few-shot prompt followed by a reviewer prompt (V3), and V3 with a corrected rule for tasks that have no owner (V4). A rule-and-schema prompt (V2) scored 96.8% strict item accuracy against 0% for the one-line baseline. The reviewer step did not improve results: in V3 and V4 it changed a correct deadline and removed a correct task, and the same prompts without the reviewer scored 96.8% (V3) and 100% (V4, tuned on the test set). The project shows that an exact schema and explicit rules matter most, and that an added checking step must be tested before it is trusted.

---

## Chapter 1: Introduction
**1.1 Context.** Student clubs, project groups and small teams hold frequent short meetings. Commitments made verbally are easily forgotten, and notes are often incomplete.
**1.2 Motivation.** Extracting commitments is a good fit for language models because the information is in natural language, but it is risky: models can invent owners, guess deadlines or turn casual remarks into tasks.
**1.3 Objectives.**
1. Define a precise extraction task with a fixed JSON output.
2. Design and compare four prompt versions.
3. Evaluate them with an answer key and objective metrics.
4. Analyse failures and discuss responsible use.
**1.4 Users.** Club coordinators, project team leads, and faculty coordinators who need minutes.
**1.5 Scope.** English and Hinglish transcripts of short meetings, using synthetic data. Out of scope: audio transcription, calendar integration, real meetings.

## Chapter 2: Problem and Domain Analysis
**2.1 Problem.** Input: transcript text with a meeting date. Output: decisions, action items with owner and deadline, and open questions.
**2.2 Why it is hard.** (a) Relative dates ("by Wednesday") must be converted using the meeting date. (b) Tasks can be reassigned or re-dated during the meeting. (c) Casual talk ("maybe someone could...") is not a commitment. (d) Some tasks have no owner or no deadline and the model must say so instead of guessing. (e) Mixed-language speech. (f) A meeting with no action items must give an empty list.
**2.3 Requirements.** Valid JSON every time; correct owner and ISO deadline; no invented items; final version of changed items only.
**2.4 Constraints.** Small test set, one model, one student, limited time.

## Chapter 3: Existing Solutions and Literature
**3.1 Existing tools.** AI meeting assistants already list action items from meetings. Otter.ai announced a "My Action Items" feature that automatically identifies action items across a user's meetings and lets users manage, reassign and check them off (Business Wire, 2024). Fireflies.ai describes sending attendees a summary that includes action items with the names of their owners and key decisions (Fireflies blog). Zoom describes AI Companion as generating a meeting summary with action items and recommended tasks after a meeting, which users can accept into a task list (Zoom blog). All three were accessed on 4 December 2026. Microsoft Teams and Google Meet were not checked and are not discussed.
**3.2 Gap.** These tools are general products, and their prompts and failure behaviour are hidden. This project makes the prompt, test set and error analysis open and reproducible, and focuses specifically on honest handling of missing owners and deadlines.
**3.3 Prompt-engineering literature.** Few-shot prompting lets a model follow a pattern from a few examples (Brown et al., 2020). Reasoning and checking steps can improve reliability (Wei et al., 2022). Iterative self-feedback (Madaan et al., 2023) and chain-of-verification (Dhuliawala et al., 2023) motivate the separate reviewer step in V3. This project tests whether such a step helps on a small extraction task; it did not (Chapter 7).

## Chapter 4: Prompt and Solution Design
**4.1 Task definition.** See 2.1.
**4.2 Output schema.**
```json
{"decisions": ["string"],
 "action_items": [{"task": "string", "owner": "string or null", "deadline": "YYYY-MM-DD or null"}],
 "open_questions": ["string"]}
```
**4.3 Workflow.** Transcript + date, then a prompt, then JSON. V1 and V2 use one call. V3 and V4 use two calls: (1) extraction with two worked examples, (2) a reviewer prompt that checks the draft against the transcript and fixes it.
```
V1:  Transcript -> [Baseline prompt] -> JSON
V2:  Transcript -> [Role + rules + schema] -> JSON
V3:  Transcript -> [Role + rules + schema + 2 examples] -> Draft JSON -> [Reviewer prompt + transcript] -> Final JSON
V4:  Same as V3, with rule 1 changed so that a task the group says must be done is kept even if nobody took it (owner null)
```
[FILL: redraw this as a simple diagram in your slides or Word.]
**4.4 Design decisions.** Temperature 0 for repeatability; first names only so matching is simple; null instead of guessing; ISO dates so they can be compared exactly.

## Chapter 5: Prompt Development and Implementation
**5.1 Versions.** See the prompt log in Appendix A and the files in `prompts/`.
- V1 baseline: "Extract the action items and decisions ... as JSON."
- V2: adds role, definitions, 7 rules, schema.
- V3: adds 2 few-shot examples (not taken from the test set) and a reviewer prompt.
- V4: V3 with one rule rewritten after error analysis. In V1-V3, rule 1 said to include an item only if someone committed to it, while rule 2 said to use null when nobody took it, so the rules contradicted each other. V4 changes rule 1 (in both the extraction and the reviewer prompt) to also keep tasks the group clearly says must be done.
**5.2 Implementation.** Python scripts: `run_experiments.py` calls the model for each transcript and version; `evaluate.py` scores the outputs. Model: gemini-3.5-flash-lite (Gemini API), temperature 0, run on 4 December 2026.

Run history, stated in full:
- V1, V2 and V3 were each run once, with the API's default output limit.
- V4 was run three times. The first run was overwritten before it was scored. Run 2 scored 87.1% strict item accuracy because the reviewer reply for t04 was cut off mid-text (invalid JSON), and the reviewer also removed a correct task in t07. I then updated `run_experiments.py` to detect cut-off replies and allow up to 8192 output tokens. Run 3 scored 93.5%. No cut-off was detected in run 3, so the change from run 2 is probably run-to-run variation. Run 3 is reported as the final V4 result; run 2 is kept in `backup/` (Appendix D).
- `evaluate.py` was updated once after the V1 results: it now reports a strict score (exact schema) and a lenient score (accepts other field names such as "assignee" and a date inside text). Model outputs were not changed.

**5.3 Test data.** 10 synthetic transcripts written to cover specific traps (Table 5.1).

| ID | Trap |
|---|---|
| t01, t02 | Clear baseline cases, relative dates |
| t03 | Task with no owner |
| t04 | Tasks with no deadline, titles (Dr., Mr.) |
| t05 | Reassigned owner and changed deadline |
| t06 | "Maybe/someday" talk that is not a commitment |
| t07 | Hinglish |
| t08 | Five items, "I'll" and "you" speakers, dependency between tasks |
| t09 | Long, noisy, six items |
| t10 | No action items (status update only) |

## Chapter 6: Evaluation and Testing
**6.1 Method.** For each transcript an answer key lists the correct items (task keywords, owner, ISO deadline) and decisions. An output item is matched to a key item by keywords in the task text; then owner and deadline are compared exactly. Unmatched output items count as false items.
**6.2 Metrics.** JSON validity; item recall (key items found); owner accuracy and deadline accuracy (among found items); strict item accuracy (found with correct owner AND deadline, out of all key items); false items; decision recall.
**6.3 Results.** Model gemini-3.5-flash-lite, temperature 0, 4 December 2026; 10 transcripts, 31 action items, 6 decisions. Strict scoring:

| Version | JSON valid | Item recall | Owner acc. | Deadline acc. | Strict item acc. | False items | Decision recall |
|---|---|---|---|---|---|---|---|
| V1 | 100% | 100% | 3.2% | 25.8% | 0.0% | 0 | 100% |
| V2 | 100% | 96.8% | 100% | 100% | 96.8% | 0 | 100% |
| V3 | 100% | 96.8% | 100% | 96.7% | 93.5% | 0 | 100% |
| V4 (run 3) | 100% | 96.8% | 100% | 96.7% | 93.5% | 0 | 100% |
| *V3, first step only (post-hoc)* | 100% | 96.8% | 100% | 100% | 96.8% | 0 | 100% |
| *V4, first step only (post-hoc)* | 100% | 100% | 100% | 100% | 100% | 0 | 100% |

Notes:
- V1 had no schema, so it named the owner field "assignee" and wrote deadlines as text such as "By Friday". Under lenient scoring V1's owner accuracy is 100%, deadline accuracy 61.3% and strict item accuracy 61.3%. Lenient scoring changes no other row.
- The two italic rows are a post-hoc analysis. They score the first-step outputs that were already produced in the V3 and V4 runs, with no new model calls and no tuning. The official V3 and V4 results are the full two-step pipelines.
- V4 was tuned on the same transcripts where V2 and V3 failed, so its 100% first-step score is optimistic.

[FILL: optional bar chart of strict item accuracy for V1 to V4.]

**6.4 Per-transcript view.** The hardest transcripts were t03 (task with no owner; missed by V2, V3 and the V3 first step), t04 (the lab-schedule deadline "end of this week") and t07 (the Hinglish poster task). No version invented a task on t06 ("maybe" talk) or t10 (no action items). [FILL: add one sentence from `results/per_transcript.csv` if you want more detail.]

**6.5 Error analysis.**

*Case 1: V1 ignores the format.* The baseline prompt did not name the fields, so the output used "assignee" instead of "owner" and left deadlines as phrases such as "By Friday". The model found the right people, but the output could not be used directly. Fix: V2 added an exact schema and the rule to convert relative dates to ISO dates.

*Case 2: V2 and V3 drop a task with no owner (t03).* The group said the sound system must be booked by the 20th, but nobody took it. V2, V3 and the V3 first step left it out. Cause: in my own prompt, rule 1 said to include an item only if someone committed to it, while rule 2 said to use null when nobody took the task. The two rules contradicted each other. Fix: V4 changed rule 1. The task was recovered in V4. [CHECK: quote the exact lines from `data/transcripts/t03.txt`.]

*Case 3: the reviewer changes a correct date (t04, V3 and V4 run 3).* "I'll send the lab schedule by the end of this week", meeting on Thursday 12 November. The first step output 2026-11-13 (correct, Friday). The reviewer step changed it to 2026-11-15 (a Sunday) in V3 and again in V4 run 3. Cause: the reviewer prompt asked to recompute relative dates but did not contain the rule that "end of this week" means Friday. Lesson: every step of a multi-step workflow needs the full rule set, and a checking step can add errors.

*Case 4: the reviewer removes a correct task (t07, V4).* A Hinglish line assigns Arjun to print the poster by the next day. In V4 runs 2 and 3, the first step contained "Print the poster" (owner Arjun, deadline 2026-11-12) and the reviewer step removed it. [CHECK: quote the exact line from `data/transcripts/t07.txt`.]

*Case 5: a cut-off reply (V4 run 2, t04).* The reviewer reply stopped in the middle of a word, so the JSON was invalid and all of t04 scored as missed (3 items and 1 decision). This was an API output fault, not a prompt result. Fix: the script now detects a non-complete finish reason and asks again, and allows longer replies.

## Chapter 7: Results and Discussion
The main gain came from V1 to V2: an exact schema and explicit rules raised strict item accuracy from 0% (61.3% under lenient scoring) to 96.8%. Without the instruction, the model also left relative dates such as "By Friday" as text.

Few-shot examples and a reviewer step (V3, V4) did not improve on V2. Where the reviewer changed a first-step result (t04 in V3 and V4 run 3, t07 in V4 runs 2 and 3), the first-step result had been correct and the final result was worse. Scoring the first steps alone gives 96.8% for V3 and 100% for V4, against 93.5% for both full pipelines. Across all runs the reviewer never fixed an error that the first step had made on this test set. This does not show that review steps never help; it shows that on this task, with this model and these reviewer prompts, I found no benefit.

V4's rule change recovered the unowned task in t03 that V2 and V3 had dropped, which shows that contradictory rules in my own prompt caused that failure. Because V4 was tuned on the transcripts where V2 and V3 failed, its 100% first-step score should not be read as expected performance on new meetings.

The differences between V2, V3 and V4 are 1 to 3 items out of 31, with one run per version (three for V4), and V4's score moved from 87.1% to 93.5% between runs 2 and 3 at temperature 0. I therefore cannot rank V2, V3 and V4 with confidence. A larger test set and repeated runs would be needed.

**Limitations.** Small synthetic test set (10 transcripts); one model; one run per version (V4 three times) and output that varies between runs even at temperature 0; V4 was tuned on the transcripts where V2 and V3 failed; V1-V3 used the API's default output limit while V4 run 3 used 8192 tokens, so the configuration is not identical across versions; keyword-based matching can miss correct items worded differently; synthetic transcripts are cleaner than real speech; no audio errors.

## Chapter 8: Responsible AI, Impact and Value
- **Privacy:** only synthetic data was used. Real meetings may contain personal information and need participants' consent.
- **Hallucination:** the main risk is invented tasks, owners or dates. In this test no version invented a task (0 false items), but the reviewer step changed one correct date and removed one correct task, so a checking step is not a safeguard by itself.
- **Bias/fairness:** name-based tasks can be mis-assigned; outputs should not be used for performance evaluation of people.
- **Human oversight:** output is a draft. A person must check it before it is shared.
- **Safety/copyright:** no copyrighted material is used; the prompts and data are original.
- **Value:** saves coordinators time and reduces forgotten follow-ups; basis for integration with task tools.

## Chapter 9: Conclusion and Future Scope
I built and compared four prompt versions for turning meeting transcripts into action items, with 10 synthetic transcripts, a hand-written answer key and an automatic scorer. A prompt with explicit rules and a JSON schema (V2) reached 96.8% strict item accuracy, compared with 0% for a one-line prompt. A second reviewer step did not help and twice damaged a correct result, and a rule in my own prompt contradicted another rule and caused a missed task until I rewrote it. The main lessons are to be explicit about format, to remove contradictions between rules, and to test any checking step before trusting it. These conclusions come from a small test set and few runs.
**Future work:** larger and real consented transcripts, several models and repeated runs, semantic matching instead of keywords, a reviewer prompt that shares the full rule set, calendar and task-tool integration, an audio-to-text pipeline.

## References
1. Brown, T. et al. (2020). Language Models are Few-Shot Learners. arXiv:2005.14165.
2. Wei, J. et al. (2022). Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. arXiv:2201.11903.
3. Madaan, A. et al. (2023). Self-Refine: Iterative Refinement with Self-Feedback. arXiv:2303.17651.
4. Dhuliawala, S. et al. (2023). Chain-of-Verification Reduces Hallucination in Large Language Models. arXiv:2309.11495.
5. Otter.ai (2024). Streamline Workflows with My Action Items (press release). Business Wire. https://www.businesswire.com/news/home/20240822543878/en. Accessed 4 December 2026.
6. Fireflies.ai. What are action items? (blog). https://fireflies.ai/blog/what-are-action-items. Accessed 4 December 2026.
7. Zoom. Meeting lifecycle with Zoom Workplace (blog). https://www.zoom.com/it/blog/meeting-lifecycle. Accessed 4 December 2026.
8. Google. Gemini API documentation for gemini-3.5-flash-lite. [CHECK: paste the exact documentation URL you used and the access date.]

## Appendices
- **Appendix A:** Prompt log and failure table (`docs/PROMPT_LOG.md`)
- **Appendix B:** Full text of the four prompts (`prompts/`)
- **Appendix C:** Test transcripts and answer key (`data/`)
- **Appendix D:** Raw model outputs (`outputs/`), the V4 run 2 outputs (`backup/`) and scoring files (`results/`)
- **Appendix E:** Screenshots of a run and of the results table
