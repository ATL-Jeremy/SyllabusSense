"""Cancel an active focus timer without adding it to study history."""
import sqlite3
from database import DB_NAME


def discard_active_focus(session_id):
    """Delete only an unfinished timer matching this id. Never touch finished history."""
    with sqlite3.connect(DB_NAME) as con:
        result = con.execute(
            "DELETE FROM focus_sessions WHERE id = ? AND finished_at IS NULL",
            (int(session_id),),
        )
        if result.rowcount != 1:
            raise ValueError("This timer is no longer active; nothing was deleted.")


def delete_saved_focus(session_id):
    """Remove a saved focus record and undo ONLY its focus-owned completion.

    Keep manually completed calendar blocks and blocks with another surviving
    finished focus record. The deletion and any status change are atomic.
    """
    with sqlite3.connect(DB_NAME) as con:
        row = con.execute("""SELECT study_session_id FROM focus_sessions
                             WHERE id=? AND finished_at IS NOT NULL""",
                          (int(session_id),)).fetchone()
        if row is None:
            raise ValueError('This saved focus session no longer exists; nothing was deleted.')
        linked_id = row[0]
        con.execute('DELETE FROM focus_sessions WHERE id=? AND finished_at IS NOT NULL',
                    (int(session_id),))
        if linked_id is not None:
            other = con.execute("""SELECT 1 FROM focus_sessions
                WHERE study_session_id=? AND finished_at IS NOT NULL LIMIT 1""",
                (linked_id,)).fetchone()
            if not other:
                con.execute("""UPDATE study_sessions
                    SET completed=0, completion_source=NULL
                    WHERE id=? AND completed=1 AND completion_source='focus'""",
                    (linked_id,))
