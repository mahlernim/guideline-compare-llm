# guideline-compare-llm

`guideline-compare-llm` is a small toolkit for converting clinical guideline PDFs into Markdown and generating structured, LLM-based comparisons between guideline documents.

The project includes:
- **PDF → Markdown conversion** using `pdf2markdown4llm`
- **Pairwise guideline comparison** using OpenAI models
- **A reusable comparison prompt** that you can customize for *any* medical or non-medical domain

> Note: The default prompt file lives at `prompt/compare.txt` and is currently written for *functional dyspepsia* guideline comparison. You should edit this file for your own topic.

---

## Features

- Batch conversion of PDFs placed in `pdf/`
- Structured, Markdown-formatted LLM comparisons of guideline pairs
- Automatic generation of comparison outputs for every pairwise combination
- Parallelized API requests with configurable worker count
- Exponential-backoff retry logic for API robustness
- Customizable comparison prompt in `prompt/compare.txt`

---

## Folder Structure

A typical layout looks like:

```text
guideline-compare-llm/
│ convert.py
│ compare_guidelines.py
│ .env                        ← Not committed (stores your API key)
│ .env.example                ← Template file for users
│ requirements.txt
│ README.md
│
├─ prompt/
│   └─ compare.txt            ← EDIT THIS FOR YOUR TOPIC
│
├─ pdf/                       ← Put your guideline PDFs here
├─ md/                        ← Output Markdown conversions
└─ output/                    ← All generated comparisons (including combined.txt)
```

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/mahlernim/guideline-compare-llm.git
cd guideline-compare-llm
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file (not included in Git history) based on `.env.example`:

```env
OPENAI_API_KEY=your_api_key_here
```

Make sure `.env` is listed in `.gitignore` and **never** commit your real API key.

---

## Usage

### 1. Convert PDFs to Markdown

1. Place your guideline PDFs inside the `pdf/` folder.
2. Run:

```bash
python convert.py
```

Markdown versions of each PDF will be written into the `md/` folder.

---

### 2. Compare Guidelines

1. Ensure `.env` contains your OpenAI API key.
2. Confirm that `md/` contains the Markdown versions of your guidelines.
3. Run:

```bash
python compare_guidelines.py
```

This will:

- Load all `*.md` files from `md/`
- Generate pairwise comparisons for every unique pair
- Save individual comparison files into `output/` as:

```text
output/<guidelineA>__<guidelineB>.txt
```

- Create a single aggregated file:

```text
output/combined.txt
```

which contains all comparisons separated by `----` lines.

---

## After Running: Recommended Synthesis Step

Once you have `output/combined.txt`, you can upload or paste it into **your preferred AI chatbot** (e.g. ChatGPT, Claude, Gemini, etc.) and ask for a higher-level synthesis across all guidelines.

**Example prompt you can paste into your chatbot:**

```text
Please read the attached combined.txt produced by guideline-compare-llm.
Create a unified synthesis that consolidates key similarities, differences,
and recommendations across the compared guidelines. Maintain a neutral,
clinical tone and output as structured Markdown.
```

You can tweak that meta-prompt depending on what kind of synthesis or report you need.

---

## Customizing the Comparison Prompt (IMPORTANT)

The bundled prompt file is:

```text
prompt/compare.txt
```

It is currently written for **functional dyspepsia** guideline comparison. To adapt the tool for another topic:

1. Open `prompt/compare.txt`.
2. Replace condition/disease-specific wording (e.g. “functional dyspepsia”) with your target topic.
3. Adjust sections, headings, and categories to match what you care about.
4. Save the file, then re-run:

```bash
python compare_guidelines.py
```

You can reuse this framework for:

- Medical guidelines (other diseases)
- Regulatory or policy documents
- Technical specifications
- Academic or consensus statements
- Any set of long-form documents that benefit from structured comparison

---

## Recommended .gitignore

A simple example:

```gitignore
.env
output/
pdf/
md/
__pycache__/
```

Adjust as needed for your environment or editors.

---

## License

MIT License.

---

## Author

Created by **Sangzin Ahn** ([@mahlernim](https://github.com/mahlernim)).
