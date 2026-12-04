# MeetingMinutes-PE 2.0

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app uses the existing `prompts/v4_extract.txt` and `run_experiments.py` files. Enter a Gemini API key in the app's sidebar. The local SQLite database is `meeting_history.db`; keep it backed up.

## Included capabilities

- Local password-protected workspaces; first account adopts legacy local meetings.
- Preserved meetings schema and existing meeting records.
- Transcript upload, templates, Gemini extraction, optional AI summaries/insights.
- Gemini audio-file transcription (not live meeting recording).
- Dashboard analytics, task priorities, risk notes, status board, deadlines calendar.
- Searchable history, meeting chat, PDF/Word/Excel/JSON exports, email-draft link.

## Important production limitations

This build is a local-first Streamlit application. SQLite is appropriate for a single-machine prototype, not a horizontally scaled public deployment. Before public deployment, migrate to managed PostgreSQL, configure a production identity provider, store API keys in deployment secrets, add authorization tests, HTTPS, backups, rate limiting, and privacy/retention controls. The built-in local login is not a substitute for a production identity provider. Sentiment and risk labels are AI suggestions and require human review. Audio transcription uses Gemini's file-input endpoint and depends on model support, file size, and accepted audio MIME types.

## Run checks

```bash
python -m py_compile app.py run_experiments.py
```
