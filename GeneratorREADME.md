# 🧩 Refute Problem Corpus - AI Generator

An interactive, AI-powered Streamlit web application designed for computer science educators to generate, test, moderate, and manage a structured **Refute Problem Corpus**. 

The app leverages **Gemini 3.6 Flash** with dynamic few-shot prompting, schema-constrained structured output (via Pydantic), and topic-aware example sampling.

---

## 📋 Table of Contents
- [Features](#-features)
- [List of Topics](#-list-of-topics)
- [How Generation Works](#-how-generation-works)
  - [System Prompt Structure](#system-prompt-structure)
  - [Procedure for Generation](#procedure-for-generation)
- [💻 Local Installation & Setup](#-local-installation--setup)
  - [1. Prerequisites](#1-prerequisites)
  - [2. Clone or Create Project Directory](#2-clone-or-create-project-directory)
  - [3. Create and Activate Virtual Environment](#3-create-and-activate-virtual-environment)
  - [4. Install Required Packages](#4-install-required-packages)
  - [5. Configure Environment Variables (`.env`)](#5-configure-environment-variables-env)
  - [6. Set Up Corpus File Structure](#6-set-up-corpus-file-structure)
  - [7. Command for Running the Application](#7-command-for-running-the-application)
- [Corpus Data Schema](#-corpus-data-schema)
- [Directory Structure](#-directory-structure)

---

## ✨ Features
* **Dynamic Few-Shot Prompting**: Automatically pulls up to 2 existing problems matching both the target language and topic from `data/problems.json` to guide the model's output formatting.
* **Support for Multi-Topic Tagging**: Select from predefined topics or create custom topics on the fly using native `st.multiselect(accept_new_options=True)`.
* **Three Pedagogical Focus Options**:
  1. *Conceptual Misconception* (populates the `misconception` field).
  2. *Incorrect Reasoning* (allows empty `misconception` field).
  3. *Common Programming Mistake* (allows empty `misconception` field).
* **Live Python Sandbox Verification**: Test-run `buggy_code` and `correct_code` against `counter_example` live in the browser.
* **ID Collision Prevention**: Automatically appends a unique numeric suffix if a generated ID already exists in `data/problems.json`.
* **Corpus Search & Download**: Filter existing problems in the sidebar by language/topic and export `data/problems.json` with one click.

---

## 🏷️ List of Topics

The application includes a predefined taxonomy of 15 CS core topics. Users can select single or multiple topics, as well as type custom topics directly into the selector:

1. **Syntax**
2. **Assignment**
3. **Data type: number**
4. **Data type: boolean**
5. **Math**
6. **Logic**
7. **Data type: string**
8. **Data type: array**
9. **Data type: tuple**
10. **Data type: dict**
11. **Conditional**
12. **Loop**
13. **Nested loop**
14. **Function**
15. **Recursion**

---

## ⚙️ How Generation Works

### System Prompt Structure
The system prompt enforces strict pedagogical rules and provides dynamic corpus context:

```text
You are an expert computer science instructor creating problems for a Refute Problem Corpus.

Target Category for this question: **{CATEGORY}**

Rules:
1. Conceptual Misconception: Fill out the `misconception` field with the underlying wrong belief.
2. Incorrect Reasoning / Common Programming Mistake: You MAY leave the `misconception` field as an empty string ("") or briefly state the flaw.
3. Keep code realistic, clean, and format line breaks properly using (\n).
4. Follow the structural style, tone, and formatting density of the provided corpus examples below.

### FEW-SHOT EXAMPLES FROM EXISTING CORPUS:
[Example 1 JSON]
[Example 2 JSON]