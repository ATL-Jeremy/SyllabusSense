"""SyllabusSense beta authentication (one Supabase client per Streamlit session).

The data layer uses st.session_state['beta_client'] for user-scoped PostgREST
requests. Always establish the authenticated session on *that same client*.
"""
import uuid

import streamlit as st
from supabase import create_client


def _clear_login():
    """Forget credentials and cloud workspace routing after sign-out/invalid session."""
    for key in ('beta_token', 'beta_refresh_token', 'beta_user_id',
                'beta_verified_user_id', 'beta_client'):
        st.session_state.pop(key, None)
    from cloud_store import clear_session
    clear_session()


def _remember_session(session):
    if not session or not session.access_token or not session.refresh_token:
        raise RuntimeError('Supabase did not return a complete session')
    st.session_state['beta_token'] = session.access_token
    st.session_state['beta_refresh_token'] = session.refresh_token


def require_user():
    st.set_page_config(page_title='SyllabusSense Beta', page_icon='🎓', layout='wide')
    try:
        url = st.secrets['SUPABASE_URL']
        key = st.secrets['SUPABASE_PUBLISHABLE_KEY']
    except (KeyError, FileNotFoundError):
        st.error('Missing Supabase URL or publishable key in Streamlit secrets.')
        st.stop()

    if 'beta_client' not in st.session_state:
        st.session_state['beta_client'] = create_client(url, key)
    client = st.session_state['beta_client']

    token = st.session_state.get('beta_token')
    refresh_token = st.session_state.get('beta_refresh_token')
    if token:
        try:
            # Restore the session on the *same client used by cloud_store*.
            # set_session refreshes expired tokens, and get_session can also
            # automatically refresh the client session before a database read.
            current = client.auth.get_session()
            if not current:
                if not refresh_token:
                    # Sessions created by older beta_auth.py versions have no
                    # saved refresh token and must be signed in again safely.
                    raise RuntimeError('Please sign in again to renew your session.')
                restored = client.auth.set_session(token, refresh_token)
                current = restored.session
            if not current:
                raise RuntimeError('Supabase session is missing')
            _remember_session(current)

            # Verify identity server-side; don't trust an unverified user ID
            # from the Streamlit session or unverified JWT claims.
            response = client.auth.get_user(current.access_token)
            user = response.user
            if not user or not user.id:
                raise RuntimeError('Supabase user verification failed')
            user_id = str(uuid.UUID(str(user.id)))
            previous_id = st.session_state.get('beta_verified_user_id')
            if previous_id and str(previous_id) != user_id:
                raise RuntimeError('Session identity changed unexpectedly')

            st.sidebar.caption('Signed in: ' + (user.email or 'student'))
            if st.sidebar.button('Sign out', key='beta_signout'):
                try:
                    client.auth.sign_out()
                finally:
                    _clear_login()
                st.rerun()
            return user_id
        except Exception:
            # Fail closed. A broken or expired session must never reach the
            # database with an anonymous or another student's credentials.
            _clear_login()
            st.warning('Your sign-in session ended. Please sign in again.')
            # A new clean client is used for the form below.
            client = create_client(url, key)
            st.session_state['beta_client'] = client

    st.session_state.pop('beta_verified_user_id', None)
    st.markdown('## 🎓 SyllabusSense · Private Beta')
    st.caption('Sign in to access your private student workspace.')
    sign_in, register = st.tabs(['Sign in', 'Create account'])
    with sign_in:
        with st.form('sign_in_form'):
            email = st.text_input('Email', key='signin_email')
            password = st.text_input('Password', type='password', key='signin_pass')
            submit = st.form_submit_button('Sign in')
        if submit:
            try:
                result = client.auth.sign_in_with_password({'email': email, 'password': password})
                _remember_session(result.session)
                st.rerun()
            except Exception:
                st.error('Unable to sign in. Check your credentials and verify your email.')
    with register:
        with st.form('register_form'):
            em = st.text_input('Email', key='signup_email')
            pw = st.text_input('Password', type='password', key='signup_pass')
            go = st.form_submit_button('Create account')
        if go:
            try:
                client.auth.sign_up({'email': em, 'password': pw})
                st.success('Check your email for the verification link, then return to sign in.')
            except Exception:
                st.error('Could not create the account. Check the email and password.')
    st.stop()
