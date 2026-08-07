import json
import os
import random
import subprocess
import sys
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import Optional

# Load environment variables from .env
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

JSON_PATH = "data/problems.json"

# Predefined CS Topic Taxonomy
DEFAULT_TOPICS = [
    "Syntax", "Assignment", "Data type: number", "Data type: boolean",
    "Math", "Logic", "Data type: string", "Data type: array",
    "Data type: tuple", "Data type: dict", "Conditional", "Loop",
    "Nested loop", "Function", "Recursion"
]

# --- Exact 11-Field Schema Matching data/problems.json ---
class RefuteProblem(BaseModel):
    id: str = Field(description="Unique ID. Convention: {P|C}_{topic_slug}_{variant_number}")
    language: str = Field(description="'python' or 'c' (lowercase)")
    topic: Optional[str] = Field(default="", description="Short comma-separated tag(s)")
    misconception: Optional[str] = Field(
        default="", 
        description="Description of misconception, incorrect reasoning, or common mistake. Can be empty."
    )
    misconception_source: Optional[str] = Field(
        default="", 
        description="Citation or 'Instructor Observation / Classroom Error'"
    )
    task: str = Field(description="Natural-language task specification")
    buggy_code: str = Field(description="Code containing the bug/error, formatted with line breaks (\\n)")
    correct_code: str = Field(description="Correct implementation, formatted with line breaks (\\n)")
    counter_example: str = Field(description="Concrete input/call triggering the failure")
    expected_behaviour: str = Field(description="Expected output/behaviour for counter-example")
    actual_behaviour: str = Field(description="Actual output produced by buggy_code")
    explanation: str = Field(description="Instructor-facing answer key explaining why buggy code fails")

# --- Helper Functions ---
def load_corpus():
    if not os.path.exists(JSON_PATH):
        return {"problems": []}
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {"problems": []}

def make_unique_id(base_id: str) -> str:
    """Feature 1: Guarantees unique ID by appending suffixes if collision detected."""
    corpus = load_corpus()
    existing_ids = {p.get("id") for p in corpus.get("problems", [])}
    if base_id not in existing_ids:
        return base_id
    
    counter = 1
    new_id = f"{base_id}_{counter}"
    while new_id in existing_ids:
        counter += 1
        new_id = f"{base_id}_{counter}"
    return new_id

def save_to_corpus(problem_dict):
    data = load_corpus()
    data["problems"].append(problem_dict)
    os.makedirs(os.path.dirname(JSON_PATH) or ".", exist_ok=True)
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def verify_python_code(code: str, test_call: str) -> str:
    """Feature 2: Safely executes Python code against counter_example in an isolated process."""
    full_script = f"{code}\n\nprint({test_call})"
    try:
        res = subprocess.run(
            [sys.executable, "-c", full_script],
            capture_output=True,
            text=True,
            timeout=3
        )
        if res.returncode == 0:
            return res.stdout.strip()
        return f"Execution Error: {res.stderr.strip()}"
    except subprocess.TimeoutExpired:
        return "Execution Error: Script timed out (>3s)"
    except Exception as e:
        return f"Execution Error: {str(e)}"

def get_few_shot_examples(corpus, target_lang: str, target_topics_str: str) -> list:
    if not corpus:
        return []

    target_topics_set = {t.strip().lower() for t in target_topics_str.split(",") if t.strip()}
    topic_matches = []
    lang_matches = []
    
    for problem in corpus:
        p_lang = problem.get("language", "").lower()
        p_topics = {t.strip().lower() for t in problem.get("topic", "").split(",") if t.strip()}
        
        if p_lang == target_lang.lower():
            lang_matches.append(problem)
            if p_topics & target_topics_set:
                topic_matches.append(problem)
                
    if len(topic_matches) >= 2:
        pool = topic_matches
    elif len(topic_matches) == 1 and len(lang_matches) > 1:
        other_lang_matches = [p for p in lang_matches if p not in topic_matches]
        return topic_matches + random.sample(other_lang_matches, 1)
    elif len(lang_matches) >= 2:
        pool = lang_matches
    else:
        pool = corpus

    num_samples = min(2, len(pool))
    return random.sample(pool, num_samples)

def generate_problem_from_gemini(lang: str, topic_str: str, category: str, request_prompt: str) -> RefuteProblem:
    client = genai.Client()
    
    corpus = load_corpus().get("problems", [])
    samples = get_few_shot_examples(corpus, lang, topic_str)
    
    few_shot_context = ""
    if samples:
        few_shot_context = "### FEW-SHOT EXAMPLES FROM EXISTING CORPUS:\n"
        for idx, sample in enumerate(samples, 1):
            few_shot_context += f"Example {idx}:\n```json\n{json.dumps(sample, indent=2)}\n```\n\n"

    prefix = "P" if lang.lower() == "python" else "C"
    first_topic = topic_str.split(",")[0] if topic_str else "general"
    slug = first_topic.lower().strip().replace(" ", "_").replace(",", "").replace(":", "")[:15]
    suggested_id = f"{prefix}_{slug}_{random.randint(10, 99)}"
    
    system_prompt = f"""
You are an expert computer science instructor creating problems for a Refute Problem Corpus.

Target Category for this question: **{category.upper()}**

Rules:
1. **Conceptual Misconception:** Fill out the `misconception` field with the underlying wrong belief.
2. **Incorrect Reasoning / Common Programming Mistake:** You MAY leave the `misconception` field as an empty string ("") or briefly state the flaw.
3. Keep code realistic, clean, and format line breaks properly using `\\n`.
4. Follow the structural style, tone, and formatting density of the provided corpus examples below.

{few_shot_context}
"""

    user_prompt = (
        f"Language: {lang.lower()}\n"
        f"Topic(s): {topic_str}\n"
        f"Pedagogical Focus: {category}\n"
        f"Suggested ID: {suggested_id}\n"
        f"Instructor Notes / Task Description: {request_prompt if request_prompt else 'Generate a common classroom error for this topic.'}"
    )

    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            response_schema=RefuteProblem,
            temperature=0.7,
        ),
    )
    
    return RefuteProblem.model_validate_json(response.text)

# --- Streamlit UI ---
st.set_page_config(page_title="Refute Problem Corpus Generator", layout="wide")
st.title("🧩 Refute Problem Corpus - AI Question Generator")

# --- Sidebar: Features 3 & 4 (Search & Direct Download) ---
with st.sidebar:
    st.header("Environment Info")
    if api_key:
        st.success("`GEMINI_API_KEY` loaded from `.env`.")
    else:
        st.error("`GEMINI_API_KEY` not found in `.env`!")
    
    st.divider()
    corpus_data = load_corpus()
    all_problems = corpus_data.get("problems", [])
    st.metric("Total Corpus Problems", len(all_problems))
    
    # Feature 4: Direct JSON Export & Download
    raw_json_str = json.dumps(corpus_data, indent=2, ensure_ascii=False)
    st.download_button(
        label="📥 Download problems.json",
        data=raw_json_str,
        file_name="problems.json",
        mime="application/json",
        use_container_width=True
    )

    st.divider()
    # Feature 3: Interactive Corpus Browser & Search Filter
    st.header("🔍 Browse Corpus")
    filter_lang = st.multiselect("Language Filter", ["python", "c"], default=["python", "c"])
    filter_topic = st.selectbox("Topic Filter", ["All"] + DEFAULT_TOPICS)
    
    filtered = [
        p for p in all_problems
        if p.get("language") in filter_lang and 
        (filter_topic == "All" or filter_topic.lower() in p.get("topic", "").lower())
    ]
    
    st.caption(f"Showing {len(filtered)} matching problem(s):")
    for prob in filtered:
        with st.expander(f"📌 {prob.get('id')} ({prob.get('language')})"):
            st.markdown(f"**Topics:** `{prob.get('topic')}`")
            st.markdown(f"**Task:** {prob.get('task')}")
            st.code(prob.get('buggy_code', ''), language=prob.get('language'))

if "active_problem" not in st.session_state:
    st.session_state.active_problem = None

# Step 1: Input Criteria Form
st.subheader("1. Enter Generation Criteria")

col_lang, col_top = st.columns([1, 2])
with col_lang:
    input_lang = st.selectbox("Language", ["python", "c"])
with col_top:
    selected_topics_list = st.multiselect(
        "Select Topic(s)",
        options=DEFAULT_TOPICS,
        default=[],
        accept_new_options=True,
        help="Choose one or multiple topics. Type a custom topic name and press Enter to add a new option."
    )
    input_topic_str = ", ".join(selected_topics_list)

input_category = st.radio(
    "Target Pedagogical Focus",
    ["Conceptual Misconception", "Incorrect Reasoning", "Common Programming Mistake"],
    horizontal=True,
    help="If Incorrect Reasoning or Common Mistake is chosen, the 'misconception' field can remain empty."
)

input_prompt = st.text_area(
    "Task Description or Instructor Observation", 
    placeholder="e.g., 'Student used = instead of == in if condition' or 'Student tried counting digits including negative sign.'"
)

if st.button("✨ Generate Refute Problem", type="primary"):
    if not api_key:
        st.error("Missing GEMINI_API_KEY in environment!")
    elif not input_topic_str:
        st.warning("Please select or add at least one topic.")
    else:
        with st.spinner("Searching topic-matched few-shots & generating problem via Gemini..."):
            try:
                result = generate_problem_from_gemini(input_lang, input_topic_str, input_category, input_prompt)
                st.session_state.active_problem = result.model_dump()
                st.success("Generated successfully! Review and moderate below.")
            except Exception as e:
                st.error(f"Generation error: {e}")

st.divider()

# Step 2: Moderation Form
if st.session_state.active_problem:
    st.subheader("2. Review & Edit Fields for data/problems.json")
    p = st.session_state.active_problem

    # Syntax-Highlighted Code Previews
    st.markdown("### Code Previews")
    prev_col1, prev_col2 = st.columns(2)
    with prev_col1:
        st.caption("Buggy Code Preview")
        st.code(p.get("buggy_code", ""), language=p.get("language", "python"))
    with prev_col2:
        st.caption("Correct Code Preview")
        st.code(p.get("correct_code", ""), language=p.get("language", "python"))

    # Feature 2: Auto-Execution Sanity Check UI
    if p.get("language") == "python":
        with st.expander("🧪 Test Run Python Code Live", expanded=False):
            st.info("Runs both functions locally against `counter_example` to verify outputs before saving.")
            if st.button("▶ Run Sandbox Test"):
                ce = p.get("counter_example", "")
                actual_res = verify_python_code(p.get("buggy_code", ""), ce)
                expected_res = verify_python_code(p.get("correct_code", ""), ce)
                
                res_col1, res_col2 = st.columns(2)
                with res_col1:
                    st.markdown("**Actual Output (from Buggy Code):**")
                    st.code(actual_res)
                with res_col2:
                    st.markdown("**Expected Output (from Correct Code):**")
                    st.code(expected_res)

    # Prepare existing topics for multiselect in moderation form
    raw_topics = [t.strip() for t in p.get("topic", "").split(",") if t.strip()]
    available_topic_options = list(dict.fromkeys(DEFAULT_TOPICS + raw_topics))

    with st.form("moderation_form"):
        # Header Metadata
        c_id, c_lang = st.columns([1.5, 1])
        with c_id:
            f_id = st.text_input("id", value=p.get("id", ""))
        with c_lang:
            f_lang = st.selectbox("language", ["python", "c"], index=0 if p.get("language") == "python" else 1)

        f_topics_selected = st.multiselect(
            "topic(s)",
            options=available_topic_options,
            default=raw_topics,
            accept_new_options=True,
            help="Modify or add topics for this problem."
        )

        f_task = st.text_area("task", value=p.get("task", ""), height=80)
        
        # Misconception Metadata (Optional)
        c_misc, c_src = st.columns(2)
        with c_misc:
            f_misc = st.text_area("misconception (Optional / Can be empty)", value=p.get("misconception", ""), height=70)
        with c_src:
            f_src = st.text_area("misconception_source (Optional)", value=p.get("misconception_source", ""), height=70)

        # Code Fields
        c_bug, c_corr = st.columns(2)
        with c_bug:
            f_buggy = st.text_area("buggy_code (raw text)", value=p.get("buggy_code", ""), height=180)
        with c_corr:
            f_correct = st.text_area("correct_code (raw text)", value=p.get("correct_code", ""), height=180)

        # Diagnostics & Outputs
        c_ce, c_exp, c_act = st.columns(3)
        with c_ce:
            f_ce = st.text_input("counter_example", value=p.get("counter_example", ""))
        with c_exp:
            f_exp = st.text_input("expected_behaviour", value=p.get("expected_behaviour", ""))
        with c_act:
            f_act = st.text_input("actual_behaviour", value=p.get("actual_behaviour", ""))

        f_explanation = st.text_area("explanation", value=p.get("explanation", ""), height=100)

        # Form Buttons
        b_acc, b_rej = st.columns([1, 1])
        with b_acc:
            submit_accept = st.form_submit_button("✅ Accept & Save to data/problems.json", type="primary", use_container_width=True)
        with b_rej:
            submit_reject = st.form_submit_button("❌ Reject", use_container_width=True)

    if submit_accept:
        # Feature 1: ID Collision Prevention Check
        final_id = make_unique_id(f_id)
        if final_id != f_id:
            st.info(f"ID '{f_id}' already existed. Saved automatically as unique ID '{final_id}'.")

        record = {
            "id": final_id,
            "language": f_lang,
            "topic": ", ".join(f_topics_selected),
            "misconception": f_misc,
            "misconception_source": f_src,
            "task": f_task,
            "buggy_code": f_buggy,
            "correct_code": f_correct,
            "counter_example": f_ce,
            "expected_behaviour": f_exp,
            "actual_behaviour": f_act,
            "explanation": f_explanation
        }
        save_to_corpus(record)
        st.session_state.active_problem = None
        st.success(f"Problem '{final_id}' successfully saved to data/problems.json!")
        st.rerun()

    if submit_reject:
        st.session_state.active_problem = None
        st.warning("Problem rejected.")
        st.rerun()