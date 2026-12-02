
import os
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

# 1. Load environment variables
load_dotenv()

# 2. Page configuration
st.set_page_config(
    page_title="AI Code Explainer",
    page_icon="🤖",
    layout="wide"
)

# 3. Retrieve API key
try:
    api_key = os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY")
except Exception:
    api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("Gemini API Key not found. Check your .env file or Streamlit Secrets.")
    st.stop()

# 4. Initialize Gemini client
try:
    client = genai.Client(api_key=api_key)
except Exception as e:
    st.error(f"Gemini initialization failed: {e}")
    st.stop()

# Use a text-generation model, never an audio-only TTS model.
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def explain_code(prompt, temperature):
    """Generate a text explanation using Gemini."""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=8192
        )
    )

    explanation = response.text

    if not explanation:
        raise ValueError(
            "Gemini returned an empty text response. Please try again."
        )

    return explanation


# 5. Main UI
st.title("🚀 Project 1: AI Code Explanation Tool")

# Sidebar settings
with st.sidebar:
    st.header("Settings")

    verbosity = st.select_slider(
        "Explanation Verbosity",
        options=["Brief", "Standard", "Comprehensive"],
        value="Standard"
    )

    temperature = st.slider(
        "Creativity (Temperature)",
        0.0, 1.0, 0.3
    )

    if st.button("Clear History"):
        st.rerun()

st.markdown(
    "### 🔍 Analyze & Understand Code\n"
    "Select the programming language and paste your code below."
)

languages = [
    "Python", "JavaScript", "Java", "C++", "C#",
    "Go", "Rust", "HTML/CSS", "SQL", "TypeScript", "Other"
]

selected_language = st.selectbox(
    "Select Programming Language",
    languages,
    index=0
)

code_input = st.text_area(
    "Enter your code here:",
    height=250,
    placeholder="def my_function():\n    return 'Hello World'"
)

if st.button("Explain Code", type="primary"):

    if not code_input.strip():
        st.warning("Please provide a code snippet first.")

    else:
        prompt = f"""
You are an expert software engineer and programming instructor.

Analyze the following {selected_language} code.

Explanation depth: {verbosity}

CODE:
```{selected_language}
{code_input}
```

Provide the following structured sections:

### 1. 🪜 Step-by-Step Explanation
Explain how the code executes, including important statements,
functions, loops, and conditions.

### 2. ⏳ Time and Space Complexity
Explain the time and space complexity using Big O notation.
If complexity cannot be determined precisely, explain your assumptions.

### 3. 🚀 Suggested Improvements
Suggest improvements for:
- Code quality
- Performance
- Readability
- Security
- Best practices

Use clear language, practical examples, and technically accurate explanations.
"""

        with st.spinner("Analyzing your code with Gemini..."):

            try:
                explanation = explain_code(prompt, temperature)

                st.divider()
                st.subheader("💡 Code Analysis")
                st.markdown(explanation)

            except Exception as e:
                st.error(f"Code generation failed: {e}")
                st.info(
                    "Check your API key, model availability, "
                    "quota and network connection."
                )
