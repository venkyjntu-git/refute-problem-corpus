# Refute Problem Corpus

A static, browsable corpus of **Refute Problems** for CS1 (introductory programming) in C and Python. 

Every refute problem expected to have : a natural-language task, code that plausibly-but-wrongly solves it, and a concrete counter-example that demonstrates the failure.

**Live site:** enable GitHub Pages on this repo (see below) and it'll be served straight from `index.html` — no build step.

---

## How it works

- All content lives in `data/problems.json`. The page (`index.html` + `js/app.js`) reads that file and renders one problem at a time, with Prev/Next navigation, a language filter (Python / C / All), and a "Reveal diagnostic" button that shows the expected vs. actual output and the explanation.
- There is **no build step**. It's plain HTML/CSS/JS — edit the JSON, commit, and GitHub Pages serves the update.

## Running locally

Because the page uses `fetch()` to load `data/problems.json`, opening `index.html` directly (`file://...`) will fail in most browsers due to CORS restrictions on local files. Serve it instead:

```bash
cd refute-problems-corpus
python3 -m http.server 8000
# then open http://localhost:8000
```
---

## Adding a new Refute Problem

Open `data/problems.json` and append a new object to the `problems` array. Use this schema:

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Unique ID. Convention: `{P\|C}_{topic_slug}_{variant_number}` — `P` for Python, `C` for C, e.g. `P_num_digits_01`. If you add a second counter-example for the same misconception, increment the variant number (`_02`, `_03`, ...). |
| `language` | string | yes | `"python"` or `"c"` (lowercase). Used by the language filter. |
| `topic` | string | no | Short comma-separated tag(s), e.g. `"loops, off-by-one"`. Shown as a small label on the card. |
| `misconception` | string | yes | One-sentence statement of the underlying wrong belief. Shown as the card title. |
| `source` | string | no | Citation(s) this misconception is drawn from. |
| `task` | string | yes | The natural-language task specification, as given to the student. |
| `buggy_code` | string | yes | The code, with `\n` for line breaks (it's rendered with line numbers). Should plausibly seem correct to someone holding the misconception. |
| `counter_example` | string | yes | A concrete input/call (or "Run as given" for scripts with no parameters) that triggers the failure. |
| `expected_output` | string | yes | What the task specification requires for that counter-example. |
| `actual_output` | string | yes | What the buggy code actually produces (including error messages, or "undefined/unpredictable" where relevant, e.g. uninitialized memory in C). |
| `explanation` | string | yes | The instructor-facing answer key: why the buggy code fails, tied to the misconception. |
| `type` | string | no | Omit for normal items. Use `"process-note"` for entries that describe a *process*-level misconception (like debugging behavior) that doesn't fit the task/code/counter-example template — the UI will render these as a plain note instead of a code panel. |

**Minimal example:**

```json
{
  "id": "P_num_digits_01",
  "language": "python",
  "topic": "strings, integers, type conversion",
  "misconception": "Counting the characters in a number's string form is the same as counting its digits (ignores the sign character in negative numbers)",
  "source": "General type-conversion misconception (cf. Qian & Lehman, 2017)",
  "task": "Write a Python function num_digits to find the total number of digits in a given integer n.",
  "buggy_code": "def num_digits(n: int) -> int:\n    return len(str(n))",
  "counter_example": "n = -1",
  "expected_output": "1",
  "actual_output": "2",
  "explanation": "str(n) includes the '-' character for negative numbers, so len(str(n)) counts the sign as if it were a digit. A correct implementation should count digits based on abs(n), with a special case for n == 0."
}
```

Validate your JSON before committing (a single trailing comma or stray quote breaks the whole page):

```bash
python3 -m json.tool data/problems.json > /dev/null && echo "valid"
```


## Project structure

```
refute-problems-corpus/
├── index.html          # page shell
├── css/style.css        # styling
├── js/app.js             # loads data/problems.json, renders + navigation
├── data/problems.json    # the corpus — edit this to add/change problems
└── README.md
```

