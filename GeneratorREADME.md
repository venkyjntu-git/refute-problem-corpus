# Refute Problem Generator

An AI-assisted Streamlit application for generating Refute Problems for introductory programming in Python and C. It uses the existing corpus as few-shot examples, generates a structured candidate with Gemini, and allows instructor review before saving it to the corpus.

---

## 1. Input → Corpus Examples → Prompt

The instructor provides **language, topic(s), pedagogical focus, and an optional task description or classroom observation**.

The generator then searches `data/problems.json` and selects up to **two relevant existing problems**, prioritizing:

1. Same language + topic
2. Same language
3. Other corpus problems

These examples are used as **few-shot context** so the model follows the corpus's existing problem structure and style.

The final Gemini request has three parts:

```text
System Instruction
        +
Few-Shot Corpus Examples
        +
Instructor Request
```

### System Instruction

The system prompt establishes Gemini's role and the rules for generating a Refute Problem.

Conceptually, it specifies:

```text
You are an expert computer science instructor creating
problems for a Refute Problem Corpus.

Target category:
{Conceptual Misconception /
 Incorrect Reasoning /
 Common Programming Mistake}

Generate an introductory programming problem containing:
- a clear task,
- plausible but incorrect code,
- correct code,
- a concrete counter-example,
- expected behaviour,
- actual behaviour,
- and an explanation of the failure.

For Conceptual Misconception:
identify the underlying incorrect belief.

For Incorrect Reasoning or Common Programming Mistake:
the misconception field may be empty or describe the underlying flaw.

Keep code realistic, clean, and properly formatted.
Follow the structure and style of the supplied corpus examples.
```

The selected corpus problems are inserted into the prompt as examples.

The instructor's request is then appended with the selected:

```text
Language
Topic(s)
Pedagogical Focus
Task / Observation
```

The model therefore generates a **new problem based on both the instructor's request and the existing corpus** rather than generating independently.

---

## 2. Structured Generation → Validation → Review

Gemini is instructed to return one structured Refute Problem containing:

```text
id
language
topic
misconception
misconception_source
task
buggy_code
correct_code
counter_example
expected_behaviour
actual_behaviour
explanation
```

The response is validated using **Pydantic** before being displayed.

For Python problems, the instructor can additionally execute the buggy and correct code against the counter-example to verify the generated behaviour.

The instructor can edit the generated fields and either:

* **Accept** → save to `data/problems.json`
* **Reject** → discard the candidate

AI output is therefore treated as a **candidate for instructor moderation**, not as automatically validated corpus content.

---

## 3. Installation and Running

### Prerequisites

Install:

* Python 3.9+
* Git
* Gemini API key

### Clone the repository

```bash
git clone https://github.com/venkyjntu-git/refute-problem-corpus.git
cd refute-problem-corpus
```

### Create and activate a virtual environment

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows**

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### Install dependencies

```bash
pip install streamlit python-dotenv google-genai pydantic
```

### Configure the Gemini API key

Create `.env` in the repository root:

```text
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

Do not commit `.env` to the repository.

### Start the generator

```bash
streamlit run app.py
```

Open the local URL displayed by Streamlit, normally:

```text
http://localhost:8501
```

---

## 4. Files and Generation Flow

The generator uses two primary files:

```text
refute-problem-corpus/
├── app.py
│   └── Streamlit AI generator
│
├── data/
│   └── problems.json
│       └── Existing and accepted Refute Problems
│
└── GeneratorREADME.md
```

The complete generation flow is:

```text
Instructor Input
      ↓
Retrieve up to 2 corpus examples
      ↓
System Prompt + Few-Shot Examples + Instructor Request
      ↓
Gemini Structured Output
      ↓
Pydantic Validation
      ↓
Instructor Review / Python Test
      ↓
Accept
      ↓
data/problems.json
```

**The corpus is both the source of few-shot examples and the destination for instructor-approved generated problems.**
