
import streamlit as st
from google import genai
from google.genai import types

print("Connecting to Gemini...", flush=True)

client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=20000)
)

try:
    print("Sending test request...", flush=True)

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents="Reply with: SyllabusSense AI is working!"
    )

    print("Gemini response:", response.text)

except Exception as error:
    print("Gemini test failed.")
    print(type(error).__name__)
    print(str(error)[:600])

finally:
    client.close()
