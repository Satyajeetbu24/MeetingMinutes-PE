# Viva questions you should be able to answer

1. **What problem does it solve?** Turning meeting talk into who-does-what-by-when, so follow-ups are not lost.
2. **Why prompt engineering and not a trained model?** No training data needed, quick to iterate, behaviour is controlled by instructions and examples, and each change can be tested.
3. **What does V2 add over V1?** Role, definitions, explicit rules (no guessing, null if missing, ISO dates, final version only), exact JSON schema.
4. **Why few-shot examples in V3?** They show the exact output style and the tricky cases (maybe-talk, changed deadline) better than rules alone.
5. **Why a second verifier prompt?** A separate pass checks the draft against the transcript, which targets invented items and wrong owners (idea related to self-refinement and chain-of-verification papers).
6. **How did you evaluate?** 10 transcripts, hand-made answer key, metrics: JSON validity, item recall, owner accuracy, deadline accuracy, false items, decision recall. Scores come from `evaluate.py`.
7. **How are items matched?** By keyword groups in the task text, then owner and deadline are compared exactly. Limitation: keyword matching can miss a correct item written with different words.
8. **What failed?** Your 3 failure cases from `results/errors.md`.
9. **Limitations?** Small synthetic data, one model, one run per prompt, keyword matching, English and Hinglish only.
10. **Responsible AI?** Synthetic data only, human review before sharing, never invent owners or deadlines, and consent is needed before recording real meetings.
11. **What would you do next?** More and real (consented) transcripts, multiple models and repeated runs, calendar or task-tool integration.
