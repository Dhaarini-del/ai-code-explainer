
import os
import time
import streamlit as st
import httpx

from dotenv import load_dotenv
from google import genai
from google.genai import types


# ==================================================
# 1. CONFIGURATION
# ==================================================

load_dotenv()

st.set_page_config(
    page_title="AI Code Explainer",
    page_icon="🤖",
    layout="wide"
)

REQUEST_TIMEOUT_MS = 45000
MAX_RETRIES_PER_MODEL = 2

# Try the lightweight model first, then use the
# full Flash model as a fallback.
GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash"
]


# ==================================================
# 2. API KEY
# ==================================================

def get_api_key():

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
        "Please configure GEMINI_API_KEY "
        "in Streamlit Secrets."
    )
    st.stop()


# ==================================================
# 3. GEMINI CLIENT
# ==================================================

try:

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=REQUEST_TIMEOUT_MS
        )
    )

except Exception as e:

    st.error("Unable to initialize Gemini.")
    st.code(str(e))
    st.stop()


# ==================================================
# 4. ERROR CLASSIFICATION
# ==================================================

def is_retryable_error(error):

    message = str(error).lower()

    retryable_codes = [
        "429",
        "500",
        "502",
        "503",
        "504"
    ]

    retryable_messages = [
        "unavailable",
        "resource_exhausted",
        "deadline exceeded",
        "timed out",
        "timeout",
        "internal server error",
        "overloaded"
    ]

    if isinstance(error, httpx.TimeoutException):
        return True

    status_code = getattr(error, "status_code", None)

    if status_code in (429, 500, 502, 503, 504):
        return True

    if any(code in message for code in retryable_codes):
        return True

    if any(term in message for term in retryable_messages):
        return True

    return False


# ==================================================
# 5. GEMINI CODE EXPLANATION
# ==================================================

def explain_code(prompt, temperature):

    last_error = None

    for model_index, model_name in enumerate(GEMINI_MODELS):

        st.info(f"Using AI model: {model_name}")

        for attempt in range(MAX_RETRIES_PER_MODEL):

            try:

                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=temperature,
                        max_output_tokens=4096
                    )
                )

                explanation = response.text

                if not explanation or not explanation.strip():
                    raise ValueError(
                        "Gemini returned an empty response."
                    )

                return explanation

            except Exception as error:

                last_error = error

                if not is_retryable_error(error):
                    raise

                # Retry the same model once.
                if attempt < MAX_RETRIES_PER_MODEL - 1:

                    wait_seconds = 3

                    st.warning(
                        f"{model_name} is temporarily unavailable. "
                        f"Retrying in {wait_seconds} seconds..."
                    )

                    time.sleep(wait_seconds)

                # If retries are exhausted, try the next model.
                else:

                    if model_index < len(GEMINI_MODELS) - 1:

                        st.warning(
                            f"{model_name} is unavailable. "
                            "Switching to the fallback model..."
                        )

    raise RuntimeError(
        "All configured Gemini models failed. "
        f"Last error: {last_error}"
    )


# ==================================================
# 6. PROMPT GENERATOR
# ==================================================

def build_prompt(language, source_code):

    return f"""
You are an expert software developer,
programming instructor, and code reviewer.

Analyze the following {language} code.

Provide a clear, accurate, beginner-friendly explanation.

Use the following structure:

## 1. Code Overview
Explain the purpose and functionality of the program.

## 2. Step-by-Step Explanation
Explain the code section by section.
Describe important statements, functions and variables.

## 3. Programming Concepts
Explain the programming concepts and techniques used.

## 4. Execution Flow
Describe how the program executes in sequence.

## 5. Expected Output
Show the expected output when it can be determined.
Explain how the output is produced.
Do not invent output.

## 6. Time and Space Complexity
Explain complexity if applicable.
Do not guess when it cannot be determined.

## 7. Improvements and Suggestions
Identify potential bugs, edge cases and improvements.

Important instructions:
- Preserve the original programming language.
- Do not invent functions or variables.
- Identify syntax and logical errors if present.
- Use code examples where helpful.
- Keep explanations understandable for beginners.

PROGRAMMING LANGUAGE: {language}

SOURCE CODE:

```{language.lower()}
{source_code}
```
"""


# ==================================================
# 7. APPLICATION HEADER
# ==================================================

st.title("🤖 AI Code Explainer")

st.markdown(
    """
    ### Understand code. Learn faster. Code smarter.

    An AI-powered tool that explains programming code,
    identifies potential issues and helps beginners
    understand how programs work.
    """
)

st.divider()


# ==================================================
# 8. INPUT SECTION
# ==================================================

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
    placeholder="Paste your programming code here..."
)


# ==================================================
# 9. GENERATE EXPLANATION
# ==================================================

if st.button("🚀 Explain Code", type="primary"):

    if not code.strip():

        st.warning("Please enter some code first.")

    else:

        prompt = build_prompt(
            programming_language,
            code
        )

        try:

            with st.spinner(
                "Analyzing your code with AI..."
            ):

                explanation = explain_code(
                    prompt,
                    temperature
                )

            st.success(
                "Your code explanation is ready!"
            )

            st.divider()

            st.subheader("💡 Code Analysis")

            st.markdown(explanation)

        except httpx.TimeoutException:

            st.error(
                "The request timed out. "
                "Try again with shorter code."
            )

        except Exception as error:

            st.error("Code generation failed.")

            st.code(str(error))

            st.info(
                "Check your API key, model access, "
                "API quota and Streamlit application logs."
            )


# ==================================================
# 10. FOOTER
# ==================================================

st.divider()

st.caption(
    "AI Code Explainer | Powered by Google Gemini"
)
