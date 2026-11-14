"""Authenticated, revision-checked cloud persistence for per-user SQLite workspace.

Preview bridge: preserves original app logic. Use user-owned PostgREST rows, not service keys.
"""
import base64
from contextlib import closing
from pathlib import Path
import sqlite3
import threading
import uuid

_LOCK = threading.RLock()


def _state():
    import streamlit as st
    uid = st.session_state.get('beta_verified_user_id')
    client = st.session_state.get('beta_client')
    if not uid or client is None or not st.session_state.get('beta_token'):
        raise RuntimeError('Sign in before accessing student data')
    return str(uuid.UUID(str(uid))), client


def _path(uid):
    """Private local copy for this browser session, not merely this user.

    Streamlit sessions for the same account may run concurrently in one server
    process. Never point two sessions at a single writable SQLite file.
    """
    import streamlit as st
    verified_uid, _ = _state()
    if uid != verified_uid:
        raise RuntimeError('Workspace owner does not match the signed-in account')
    session_uid = st.session_state.get('cloud_local_session_uid')
    session_owner = st.session_state.get('cloud_local_session_owner')
    if session_uid is None or session_owner != uid:
        session_uid = uuid.uuid4().hex
        st.session_state['cloud_local_session_uid'] = session_uid
        st.session_state['cloud_local_session_owner'] = uid
    # Both values are UUID-derived, not user-controlled filesystem paths.
    path = Path(__file__).resolve().parent / 'cloud_student_data' / f'{uid}-{session_uid}.db'
    path.parent.mkdir(exist_ok=True)
    return path


def workspace_path():
    """Database path for the signed-in session, including widget callbacks."""
    uid, _ = _state()
    return _path(uid)


def _download(client, uid):
    response = client.table('student_workspaces').select('snapshot,revision').eq('user_id',uid).limit(1).execute()
    return response.data[0] if response.data else None


def initialize():
    """Fetch fresh data once per login session; fail closed when cloud unavailable."""
    import streamlit as st
    uid, client = _state()
    if (st.session_state.get('cloud_workspace_initialized') == uid
            and st.session_state.get('cloud_workspace_local_session_uid') == st.session_state.get('cloud_local_session_uid')
            and workspace_path().exists()):
        return
    row = _download(client, uid)
    path = _path(uid)
    data = base64.b64decode(row['snapshot'], validate=True) if row and row.get('snapshot') else b''
    # Do not accidentally use a stale local database if cloud has no record.
    if data and not data.startswith(b'SQLite format 3\x00'):
        raise RuntimeError('Cloud database is invalid. Refusing to overwrite student work.')
    with _LOCK:
        path.unlink(missing_ok=True)
        if data:
            path.write_bytes(data)
        st.session_state['cloud_workspace_revision'] = int(row['revision']) if row else None
        st.session_state['cloud_workspace_initialized'] = uid
        st.session_state['cloud_workspace_local_session_uid'] = st.session_state['cloud_local_session_uid']


def save():
    """Upload committed SQLite state with optimistic concurrency protection."""
    import streamlit as st
    uid, client = _state()
    if (st.session_state.get('cloud_workspace_initialized') != uid
        or st.session_state.get('cloud_workspace_local_session_uid') != st.session_state.get('cloud_local_session_uid')):
        raise RuntimeError('Cloud session not initialized; changes not synchronized')
    path = _path(uid)
    with _LOCK:
        # Snapshot into an in-memory SQLite database, never a temporary file.
        # This avoids WinError 32 when Windows locks snapshot.db on cleanup.
        # SQLite backup() gives a transactionally consistent committed snapshot.
        with closing(sqlite3.connect(path)) as src:
            with closing(sqlite3.connect(':memory:')) as snapshot:
                src.backup(snapshot)
                try:
                    payload = snapshot.serialize()
                except AttributeError as exc:
                    raise RuntimeError(
                        'This Python SQLite build does not support serialize(); '
                        'use Python 3.11+ with SQLite serialization support.'
                    ) from exc
        encoded = base64.b64encode(payload).decode('ascii')
        if len(encoded) > 8_000_000:
            raise RuntimeError('Workspace exceeds preview cloud size limit; no changes uploaded.')
        version = st.session_state.get('cloud_workspace_revision')
        if version is None:
            response = client.table('student_workspaces').insert({'user_id':uid, 'snapshot':encoded, 'revision':1}).execute()
            if not response.data:
                raise RuntimeError('Cloud save not confirmed')
            st.session_state['cloud_workspace_revision'] = 1
        else:
            response = (client.table('student_workspaces').update({'snapshot':encoded,'revision':version+1})
                        .eq('user_id',uid).eq('revision',version).execute())
            if not response.data:
                st.session_state.pop('cloud_workspace_initialized', None)
                raise RuntimeError('Workspace was modified in another session. Reload before editing again.')
            st.session_state['cloud_workspace_revision'] = version+1


def clear_session():
    import streamlit as st
    for key in ('cloud_workspace_initialized','cloud_workspace_revision','cloud_workspace_local_session_uid',
                'cloud_local_session_uid','cloud_local_session_owner'):
        st.session_state.pop(key,None)
