import os
import time
import streamlit as st
import httpx

from dotenv import load_dotenv
from google import genai
from google.genai import types


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

st.set_page_config(
    page_title="AI Code Explainer",
    page_icon="🤖",
    layout="wide"
)

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

REQUEST_TIMEOUT_MS = 45_000
MAX_RETRIES = 3


# --------------------------------------------------
# API KEY CONFIGURATION
# --------------------------------------------------

def get_api_key():
    """Load Gemini API key from environment or Streamlit Secrets."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY")
        except Exception:
            api_key = None

    return api_key


api_key = get_api_key()

if not api_key:
    st.error(
        "Gemini API key not found. "
        "Add GEMINI_API_KEY to Streamlit Secrets."
    )
    st.stop()


# --------------------------------------------------
# GEMINI CLIENT
# --------------------------------------------------

try:
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=REQUEST_TIMEOUT_MS
        )
    )

except Exception as e:
    st.error(f"Gemini initialization failed: {e}")
    st.stop()


# --------------------------------------------------
# GEMINI CODE EXPLANATION
# --------------------------------------------------

def explain_code(prompt, temperature):
    """
    Generate a code explanation using Gemini.
    Retries temporary API failures and handles timeouts.
    """

    last_error = None

    for attempt in range(MAX_RETRIES):

        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=4096
                )
            )

            explanation = response.text

            if not explanation or not explanation.strip():
                raise ValueError(
                    "Gemini returned an empty response. "
                    "Please try again."
                )

            return explanation

        except Exception as e:

            last_error = e
            error_message = str(e).lower()

            retryable_statuses = (
                "429",
                "500",
                "502",
                "503",
                "504",
                "unavailable",
                "resource_exhausted",
                "deadline exceeded",
                "timed out",
                "timeout"
            )

            should_retry = any(
                status in error_message
                for status in retryable_statuses
            ) or isinstance(e, httpx.TimeoutException)

            if not should_retry:
                raise

            if attempt < MAX_RETRIES - 1:
                wait_time = 2 ** (attempt + 1)

                st.warning(
                    f"Gemini is temporarily unavailable. "
                    f"Retrying in {wait_time} seconds "
                    f"({attempt + 2}/{MAX_RETRIES})..."
                )

                time.sleep(wait_time)

    raise RuntimeError(
        f"Gemini failed after {MAX_RETRIES} attempts. "
        f"Last error: {last_error}"
    )


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

st.title("🤖 AI Code Explainer")

st.markdown(
    """
    Understand code more easily with AI.

    Enter your code, select its programming language,
    and get a detailed explanation.
    """
)

st.divider()


# --------------------------------------------------
# INPUT SECTION
# --------------------------------------------------

col1, col2 = st.columns([2, 1])

with col1:

    programming_language = st.selectbox(
        "Select Programming Language",
        [
            "Python",
            "Java",
            "C",
            "C++",
            "JavaScript",
            "TypeScript",
            "HTML",
            "CSS",
            "SQL",
            "PHP",
            "Go",
            "Rust",
            "Other"
        ]
    )

with col2:

    temperature = st.slider(
        "Creativity",
        min_value=0.0,
        max_value=1.0,
        value=0.3,
        step=0.1
    )


code = st.text_area(
    "Paste Your Code Here",
    height=300,
    placeholder="Enter your code here..."
)


# --------------------------------------------------
# EXPLANATION PROMPT
# --------------------------------------------------

def build_prompt(language, source_code):

    return f"""
You are an expert software developer and programming instructor.

Analyze the following {language} code and explain it clearly.

Follow this structure:

1. CODE OVERVIEW
   - Explain what the program does.
   - Identify its main purpose.

2. STEP-BY-STEP EXPLANATION
   - Explain the code section by section.
   - Explain important statements and functions.
   - Keep the explanation beginner-friendly.

3. IMPORTANT CONCEPTS
   - Explain the programming concepts used.
   - Explain relevant data structures and algorithms.

4. EXECUTION FLOW
   - Describe how the program executes.
   - Explain the order of operations.

5. OUTPUT
   - Show the expected output if it can be determined.
   - Explain how the output is produced.

6. TIME AND SPACE COMPLEXITY
   - Include this only when meaningful.
   - Explain your reasoning.

7. IMPROVEMENTS
   - Suggest meaningful improvements.
   - Mention potential bugs or edge cases.

Important:
- Do not invent program output.
- If the code has errors, identify them.
- Preserve the original programming language.
- Use code examples where useful.
- Explain technical terms simply.

CODE:

```{language.lower()}
{source_code}
```
"""


# --------------------------------------------------
# GENERATE EXPLANATION
# --------------------------------------------------

if st.button("🚀 Explain Code", type="primary"):

    if not code.strip():

        st.warning("Please enter some code before proceeding.")

    else:

        prompt = build_prompt(
            programming_language,
            code
        )

        try:

            with st.spinner(
                "Analyzing your code with Gemini..."
            ):

                explanation = explain_code(
                    prompt,
                    temperature
                )

            st.success("Code explanation generated successfully!")

            st.divider()

            st.subheader("💡 Code Analysis")

            st.markdown(explanation)

        except httpx.TimeoutException:

            st.error(
                "The Gemini request timed out. "
                "Please try again with shorter code."
            )

        except Exception as e:

            st.error("Code generation failed.")

            st.code(str(e))

            st.info(
                "Check your API key, model availability, "
                "API quota and Streamlit logs."
            )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "AI Code Explainer | Powered by Google Gemini"
)
