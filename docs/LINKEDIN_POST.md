# LinkedIn post (fill the brackets with REAL numbers, then post)

I just finished my Prompt Engineering mini-project at Bennett University: turning messy meeting transcripts into clear action items.

The problem: in student clubs and project teams, meetings end with "we'll sort it out" and nobody knows who does what by when.

What I built: a prompt workflow that reads a transcript and returns JSON with decisions, action items (owner + deadline) and open questions. I tested three prompt versions on 10 synthetic meetings, including tricky ones: reassigned tasks, "maybe" talk, missing owners, Hinglish and a meeting with zero action items.

Results (same model, temperature 0):
- V1 baseline (one line): [FILL]% of items fully correct
- V2 (rules + schema): [FILL]%
- V3 (few-shot + reviewer step): [FILL]%

What I learned:
1. [FILL, e.g. the biggest gain came from the rule "never guess an owner"]
2. [FILL, e.g. the reviewer step caught invented tasks but sometimes removed real ones]
3. Define the scoring rubric BEFORE tuning prompts, otherwise you only see what you want to see.

Limits: small synthetic test set, one model, human review is still needed before sharing minutes.

Code, prompts and test data: [GitHub link]
Video walkthrough: [YouTube link]

#PromptEngineering #GenerativeAI #LLM #BennettUniversity
