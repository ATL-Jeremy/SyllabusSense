SyllabusSense — Study Planner & Focus Mode update (2026-12-03)

CHANGED FILES (place in the main SyllabusSense folder, replacing existing versions):
  app.py
  study_schedule.py
  database.py
  focus_discard.py
NEW FILE:
  priority_scoring.py

What changed:
  1. Deadline urgency now declines smoothly, keeping grade weight, confidence,
     estimated study hours, and manual priority as independent score components.
  2. Generate / refresh multi-week plan uses saved weekday availability across
     future weeks, up to 180 days, ending before the latest relevant due date.
     Unallocated hours are calculated over that same planning horizon.
  3. Completing a calendar-linked Focus Mode timer records its completion source.
     Deleting the finished record reopens the study block only if no other
     completed focus record supports it and the block wasn't manually completed.
  4. Dashboard shows a separate 'Focus sessions saved' metric.

Safety:
  - No .env, secrets.toml, API keys, databases, or credentials are included.
  - No existing assignments, scheduled completed sessions, or focus history
    are deleted by the database migration.
  - Refreshing a multi-week plan WILL replace unfinished study sessions in its
    displayed horizon, including previously manually moved unfinished blocks.
    Completed sessions remain preserved. Take a database backup before deploying.
  - Never commit a .env, secrets.toml, or local database to GitHub.

Validation: Python syntax verified; six local behavioral tests passed.
Not validated: end-to-end behavior on your deployed Streamlit instance.
