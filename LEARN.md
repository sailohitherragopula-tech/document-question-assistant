# Understand this project

Read the files in this order. Each one is short.

| Order | File | What it does |
|---|---|---|
| 1 | `documents.py` | Reads the document, cuts it into passages, finds the best ones |
| 2 | `prompts.py` | The instructions for the model, in three versions |
| 3 | `tools.py` | The two tools: search and calculator |
| 4 | `language_model.py` | Sends messages to the model and gets the reply |
| 5 | `assistant.py` | Joins all of the above. The function `ask` is the heart of the project |
| 6 | `app.py` | The web page |
| 7 | `evaluate.py` | Measures how good the answers are |

## Follow one question from start to end

Question: "My library book is 10 days late. How much is the charge?"

1. `documents.py` finds the 3 passages that best match words such as "library", "book" and "late".
2. `assistant.py` puts the rules, the 3 passages and the question into one message.
3. The model reads that the charge is 2 rupees for the first 7 days and 5 rupees after that.
4. The model asks for the calculator with `7 * 2 + 3 * 5`.
5. Our code works it out and sends back `29`.
6. The model writes the answer and adds the passage number.
7. `app.py` shows the answer with the source passage.

A small model does not always choose the calculator. Open "Tools the model used" on the page to see what really happened.

## Try these changes yourself

These make the project your own. Run `python evaluate.py` before and after, and write down what changed.

1. Write a fourth prompt version in `prompts.py` and see whether it scores higher.
2. Change `PASSAGES_PER_SEARCH` in `assistant.py` from 3 to 1, then to 5.
3. Add 5 questions of your own to `evaluation_questions.json`.
4. Replace the sample handbook with a real document that you are allowed to share, and write new questions.
5. Add a third tool, for example one that counts the days between two dates.

## Questions an interviewer may ask

**Why not send the whole document to the model?**
Long documents may not fit, cost more, take longer, and make it easier for the model to miss the right part.

**What is Retrieval-Augmented Generation?**
Finding the relevant text first and giving it to the model, so that its answer rests on that text and not only on what it learned in training.

**How do you reduce made-up answers?**
The rules allow only the given passages, there is an exact sentence for "not found", and each answer shows its source. Four test questions have no answer in the document, to check that this works.

**Does the model run the tools?**
No. It only asks for a tool by name. Our Python code decides whether to run it and sends the result back.

**Why not use Python's `eval` for the calculator?**
`eval` would run any code the model wrote, which is dangerous. This calculator accepts only numbers and basic arithmetic.

**What is BM25?**
A classic search formula. It gives a passage more points for containing the words of the question, and more for rare words than for common ones.

**What would you improve next?**
Search by meaning using embeddings, test on longer real documents, and remember earlier questions in the conversation.

## Legends

| Term | Meaning |
|---|---|
| Large language model | A program trained on a huge amount of text to understand and write language |
| Prompt | The instructions and text given to the model |
| Few-shot examples | Worked examples placed in the prompt to show the model what a good reply looks like |
| Passage | A short piece of the document, about 110 words |
| Context | Everything the model can see when it writes a reply |
| Tool | A function in our code that the model may ask us to run |
| Evaluation | Testing with questions whose answers are already known |
| Embedding | A list of numbers that represents the meaning of a text |
| Ollama | A program that runs language models on your own computer |
| Streamlit | A Python library for making simple web pages |
| Markdown | Plain text with simple marks for headings and lists |
