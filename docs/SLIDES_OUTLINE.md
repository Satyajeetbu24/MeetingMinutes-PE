# Slides outline (8 slides)

1. **Title**: MeetingMinutes-PE, name, reg. no., course, links (repo, video, LinkedIn).
2. **Problem**: Clubs and project teams lose track of who does what by when. Show a messy transcript snippet.
3. **Task definition**: Input transcript + date, output JSON (decisions, action items with owner and deadline, open questions). Show the schema.
4. **Method**: Diagram of the three versions: V1 baseline, V2 rules + schema, V3 few-shot + verifier. (Simple boxes and arrows.)
5. **Test set and metrics**: 10 synthetic transcripts, 31 action items, 6 decisions. Traps list. Metrics: JSON validity, item recall, owner accuracy, deadline accuracy, false items.
6. **Results**: Your table or bar chart from `results/summary.md`.
7. **Failure analysis and limits**: 3 failure cases, small test set, one model, synthetic data, English/Hinglish only.
8. **Responsible AI and conclusion**: Human review before sharing, no personal data, what you learned, future work.
