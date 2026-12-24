"""Measures how well the assistant works.

It asks 20 questions with known answers, once for each prompt version, and counts:
  search    the search step found the passage that holds the answer
  correct   the reply contains the expected facts, or admits that the answer is missing
  source    the reply is correct and also points to the passage that holds the answer

Run all of it:            python evaluate.py
Run a quick check:        python evaluate.py --limit 3 --prompts strict
Check the search only:    python evaluate.py --search-only
Final check:              python evaluate.py --final

The final check uses 12 other questions. Use it only after the prompts are finished,
because a prompt that was improved on the 20 questions may simply fit those questions.
"""

import argparse
import json
import re
from datetime import date
from pathlib import Path

from assistant import PASSAGES_PER_SEARCH, ask
from documents import PassageSearch, read_pages, split_into_passages
from language_model import LanguageModel, LanguageModelError
from prompts import PROMPTS

FOLDER = Path(__file__).parent
ADMITS_MISSING = re.compile(
    r"could not find|couldn't find|cannot find|not (?:be )?(?:mention|specif|provid|stat|includ|contain|list|given|found|available)"
    r"|(?:does not|do not|doesn't|don't) (?:\w+ )?(?:mention|specif|provid|stat|includ|contain|list|give|say)"
    r"|no (?:information|mention|details)|none of the (?:\w+ )?passages",
    re.IGNORECASE,
)


def simplify(text):
    """Lower case, single spaces, 1,500 written as 1500 and 9.0 written as 9."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    text = re.sub(r"(?<=\d)\.0+(?!\d)", "", text)
    return " ".join(text.split())


def contains(text, fact):
    """Look for a whole word or number, so that 5 is not found inside 15."""
    return re.search(rf"(?<![\w.]){re.escape(simplify(fact))}(?!\w|\.\d)", simplify(text)) is not None


def is_correct(item, reply):
    if not item["facts"]:  # the document does not hold the answer
        return ADMITS_MISSING.search(reply) is not None
    if "could not find" in simplify(reply):  # gave up although the answer is there
        return False
    # Each fact is a list of accepted spellings, for example ["2", "two"].
    return all(any(contains(reply, spelling) for spelling in fact) for fact in item["facts"])


def holds_evidence(item, passages):
    return any(simplify(item["evidence"]) in simplify(p.text) for p in passages)


def percent(part, whole):
    return f"{part} of {whole} ({100 * part / whole:.0f}%)" if whole else "not measured"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="use only the first few questions")
    parser.add_argument("--prompts", nargs="+", choices=list(PROMPTS), default=list(PROMPTS))
    parser.add_argument("--search-only", action="store_true")
    parser.add_argument("--final", action="store_true", help="use the 12 final questions")
    options = parser.parse_args()

    document = FOLDER / "sample_documents" / "college_handbook.md"
    search = PassageSearch(split_into_passages(read_pages(document.name, document.read_bytes())))
    question_file = "final_questions.json" if options.final else "evaluation_questions.json"
    items = json.loads((FOLDER / question_file).read_text(encoding="utf-8"))[: options.limit]
    answerable = [item for item in items if item["facts"]]

    found = sum(holds_evidence(i, search.find(i["question"], PASSAGES_PER_SEARCH)) for i in answerable)
    print(f"Search found the right passage: {percent(found, len(answerable))}")
    if options.search_only:
        return

    try:
        model = LanguageModel()
        print(f"Language model: {model.model}\n")
        rows, details = [], []
        for prompt_name in options.prompts:
            correct = sources = 0
            for number, item in enumerate(items, start=1):
                answer = ask(item["question"], search, model, prompt_name)
                right = is_correct(item, answer.text)
                source = right and bool(item["facts"]) and holds_evidence(item, answer.cited)
                correct += right
                sources += source
                details.append({
                    "prompt": prompt_name, "question": item["question"], "reply": answer.text,
                    "correct": right, "source": source if item["facts"] else None, "tools": answer.steps,
                })
                print(f"{prompt_name:22} {number:2}/{len(items)} {'correct' if right else 'WRONG':8} {item['question']}", flush=True)
            rows.append(f"| {prompt_name} | {percent(correct, len(items))} | {percent(sources, len(answerable))} |")
    except LanguageModelError as problem:
        print(f"\nStopped: {problem}")
        raise SystemExit(1)

    summary = "\n".join([
        f"Language model: `{model.model}`. Date: {date.today().isoformat()}. Questions: {len(items)}.",
        "",
        f"The search step found the right passage for {percent(found, len(answerable))} of the answerable questions.",
        "",
        "| Prompt version | Correct replies | Correct with the right source |",
        "|---|---|---|",
        *rows,
    ])
    results = FOLDER / "results"
    results.mkdir(exist_ok=True)
    complete = options.limit is None and options.prompts == list(PROMPTS)
    name = ("final" if options.final else "full") if complete else "quick_check"
    (results / f"{name}.md").write_text(summary + "\n", encoding="utf-8")
    (results / f"{name}.json").write_text(json.dumps(details, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + summary)
    print(f"\nSaved in the results folder as {name}.md and {name}.json")

    if complete:  # only a complete run may change the scores shown in the README
        readme = FOLDER / "README.md"
        text = readme.read_text(encoding="utf-8")
        mark = "final results" if options.final else "results"
        text = re.sub(rf"(<!-- {mark} start -->).*(<!-- {mark} end -->)",
                      lambda m: f"{m[1]}\n{summary}\n{m[2]}", text, flags=re.DOTALL)
        readme.write_text(text, encoding="utf-8")
        print("The results table in README.md was updated.")


if __name__ == "__main__":
    main()
