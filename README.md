# Document Question Assistant

An assistant that answers questions about a document using a large language model, shows the passage each answer came from, and is tested on 20 questions with known answers.

It runs on your own computer with [Ollama](https://ollama.com), so no key or payment is needed. Google Gemini can be used instead.

## What it does

1. Upload a PDF, text or Markdown file, or use the sample college handbook.
2. Ask a question in plain English.
3. Read the answer and open the source passage to check it.

If the document does not hold the answer, the assistant is instructed to say so instead of guessing.

## How it works

```mermaid
flowchart LR
    A[Document] --> B[Split into passages]
    B --> C[Search: best 3 passages]
    Q[Question] --> C
    C --> D[Large language model]
    D -->|needs more text| E[search_document tool]
    D -->|needs arithmetic| F[calculator tool]
    E --> D
    F --> D
    D --> G[Answer with source numbers]
```

| Idea | Where it is | What was done |
|---|---|---|
| Retrieval-Augmented Generation | `documents.py`, `assistant.py` | The best passages are found first and given to the model |
| Prompt techniques | `prompts.py` | Several versions are compared, from one basic sentence to strict rules with worked examples |
| Tools integration | `tools.py` | The model can search again or use a calculator that accepts only arithmetic |
| Context engineering | `assistant.py` | Three short passages are sent at a time instead of the whole document |
| Evaluation | `evaluate.py` | 20 questions: 12 direct, 4 that need arithmetic, 4 with no answer in the document. 12 more are kept for a final check |

## Results

<!-- results start -->
Language model: `qwen2.5:3b`. Date: 2026-12-24. Questions: 20.

The search step found the right passage for 16 of 16 (100%) of the answerable questions.

| Prompt version | Correct replies | Correct with the right source |
|---|---|---|
| basic | 18 of 20 (90%) | 0 of 16 (0%) |
| strict | 11 of 20 (55%) | 0 of 16 (0%) |
| strict_with_examples | 15 of 20 (75%) | 7 of 16 (44%) |
| my_prompt | 17 of 20 (85%) | 12 of 16 (75%) |
<!-- results end -->

### Final check on 12 other questions

<!-- final results start -->
Language model: `qwen2.5:3b`. Date: 2026-12-24. Questions: 12.

The search step found the right passage for 10 of 10 (100%) of the answerable questions.

| Prompt version | Correct replies | Correct with the right source |
|---|---|---|
| basic | 11 of 12 (92%) | 0 of 10 (0%) |
| strict | 6 of 12 (50%) | 1 of 10 (10%) |
| strict_with_examples | 8 of 12 (67%) | 3 of 10 (30%) |
| my_prompt | 10 of 12 (83%) | 8 of 10 (80%) |
<!-- final results end -->

### What the results show

- The one-sentence `basic` prompt gives the most correct replies, but it never shows a source, so its answers cannot be checked.
- `my_prompt` gives almost as many correct replies and most of them show the right source. It is the version used by the web page.
- The strict rules made this small model too careful. It often replied "I could not find this in the document" although the answer was in the passages it was given.
- `my_prompt` was improved after looking at the first 20 questions. The 12 final questions were not used for that. Both sets are small, so a difference of one or two replies may be chance.
- The replies were marked by a program that looks for expected facts. All replies are in the `results` folder.

## How to run it

You need [Python](https://www.python.org/downloads/) 3.10 or newer and [Ollama](https://ollama.com/download).

On Windows, double-click `START.bat`. On any system:

```
pip install -r requirements.txt
ollama pull qwen2.5:3b
streamlit run app.py
```

The program picks the smallest installed Ollama model that supports tools. To choose another model, or to use Google Gemini, copy `.env.example` to `.env` and change the settings there.

```
python evaluate.py     # measure the quality
python -m pytest       # run the automatic tests
```

## Limits

- The search matches words, not meanings. A question that shares no words with the document may find nothing.
- The test document is short and was written for this project, so scores on long real documents may be lower.
- Scoring looks for expected facts in the reply. It can miss an answer that is worded unusually, or accept one that also contains a mistake.
- Each question is answered on its own. Earlier questions are not remembered.
- Scanned documents do not work, because they hold pictures and not text.

## License

MIT
