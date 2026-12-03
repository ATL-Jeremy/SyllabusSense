SyllabusSense v3 — Compact Review + Grading Weights

1. Back up your current SyllabusSense folder or commit it to GitHub (you already committed v2).
2. Stop Streamlit (Ctrl+C) before replacing files.
3. Copy app.py, database.py and ai_analysis.py into your existing SyllabusSense directory.
   DO NOT replace or delete syllabussense.db or .streamlit/secrets.toml.
4. Use .\.venv\Scripts\python.exe -m streamlit run app.py
5. Upload the CSCI1100 test syllabus, click Analyze, verify the compact table,
   and check dates and weights. For a safe trial, uncheck Save for all except one item.
6. Click Save verified assignments and confirm one row is saved with a weight in the dashboard.
7. Verify old assignments still exist and remain completed/unfinished as before.
8. Only after testing: git add app.py database.py ai_analysis.py; git commit; git push.

Migration: On first run, CREATE TABLE IF NOT EXISTS keeps existing data, and a new
nullable grading_weight REAL column is added to existing SQLite assignments.
Old assignments retain NULL weights. Database is kept local and outside Git.

Important: Test data previously imported under the same name/course/date will
be skipped as duplicates. Choose a new item or use a different sample syllabus.
No API key is included. No billing or API usage happens until you click Analyze.
