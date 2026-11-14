"""Local beta sign-in gate. This is NOT production-grade hosted persistence."""
import uuid
import streamlit as st
from supabase import create_client


def require_user():
    st.set_page_config(page_title='SyllabusSense Beta', page_icon='🎓', layout='wide')
    try:
        url = st.secrets['SUPABASE_URL']
        key = st.secrets['SUPABASE_PUBLISHABLE_KEY']
    except (KeyError, FileNotFoundError):
        st.error('Missing Supabase URL or publishable key in beta .streamlit/secrets.toml')
        st.stop()
    # Each Streamlit session owns its own authenticated Supabase client.
    if 'beta_client' not in st.session_state:
        st.session_state.beta_client = create_client(url, key)
    client = st.session_state.beta_client
    token = st.session_state.get('beta_token')
    if token:
        try:
            user = client.auth.get_user(token).user
            if user and user.id:
                user_id = str(uuid.UUID(str(user.id)))
                st.sidebar.caption('Signed in: ' + (user.email or 'student'))
                if st.sidebar.button('Sign out', key='beta_signout'):
                    try: client.auth.sign_out()
                    except Exception: pass
                    st.session_state.pop('beta_token', None)
                    st.session_state.pop('beta_user_id', None)
                    st.session_state.pop('beta_verified_user_id', None)
                    from cloud_store import clear_session
                    clear_session()
                    st.rerun()
                return user_id
        except Exception:
            st.session_state.pop('beta_token', None)
            st.session_state.pop('beta_user_id', None)
            from cloud_store import clear_session
            clear_session()

    st.session_state.pop('beta_verified_user_id', None)
    st.markdown('## 🎓 SyllabusSense · Private Beta Preview')
    st.caption('Original interface with Supabase login. Local test only — not for shared cloud deployment.')
    sign_in, register = st.tabs(['Sign in', 'Create account'])
    with sign_in:
        with st.form('sign_in_form'):
            email = st.text_input('Email', key='signin_email')
            password = st.text_input('Password', type='password', key='signin_pass')
            submit = st.form_submit_button('Sign in')
        if submit:
            try:
                result = client.auth.sign_in_with_password({'email': email, 'password': password})
                if not result.session: raise ValueError('No login session returned')
                st.session_state.beta_token = result.session.access_token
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
