"""Joins everything together: search, instructions, language model and tools."""

import json
import re
from dataclasses import dataclass, field

from prompts import DEFAULT_PROMPT, PROMPTS
from tools import TOOL_DESCRIPTIONS, calculate

PASSAGES_PER_SEARCH = 3
MAXIMUM_TOOL_ROUNDS = 3
MAXIMUM_TOOLS_PER_ROUND = 3  # a small model once asked for the same search 45 times


@dataclass
class Answer:
    text: str
    shown: dict = field(default_factory=dict)  # every passage the model was given, by number
    steps: list = field(default_factory=list)  # which tools the model used

    @property
    def cited(self):
        """The passages that the answer refers to, ignoring numbers that were never shown."""
        numbers = []
        for group in re.findall(r"\[([\d,\s]+)\]", self.text):
            numbers += [int(number) for number in re.findall(r"\d+", group)]
        return [self.shown[number] for number in dict.fromkeys(numbers) if number in self.shown]


def format_passages(passages):
    if not passages:
        return "No matching passages were found."
    return "\n\n".join(f"[{p.number}] {p.heading}\n{p.text}" for p in passages)


def run_tool(call, search, answer):
    """Run one tool that the model asked for and return the result as text."""
    name = call["function"]["name"]
    try:
        inputs = json.loads(call["function"]["arguments"] or "{}")
        if name == "search_document":
            passages = search.find(str(inputs["query"]), PASSAGES_PER_SEARCH)
            answer.shown.update({p.number: p for p in passages})
            answer.steps.append(f"Searched the document for: {inputs['query']}")
            return format_passages(passages)
        if name == "calculator":
            result = calculate(str(inputs["expression"]))
            answer.steps.append(f"Calculated: {inputs['expression']} = {result}")
            return str(result)
        return f"There is no tool called {name}."
    except (ValueError, KeyError, TypeError, SyntaxError, ZeroDivisionError, RecursionError) as problem:
        # The model reads this message and can correct its request.
        answer.steps.append(f"The request to {name} failed")
        return f"The tool failed: {problem}"


def ask(question, search, model, prompt_name=DEFAULT_PROMPT):
    """Answer one question about the document."""
    answer = Answer(text="")

    # Context engineering: send only the best passages and not the whole document.
    passages = search.find(question, PASSAGES_PER_SEARCH)
    answer.shown = {p.number: p for p in passages}
    messages = [
        {"role": "system", "content": PROMPTS[prompt_name]},
        {"role": "user", "content": f"Passages:\n\n{format_passages(passages)}\n\nQuestion: {question}"},
    ]

    for round_number in range(MAXIMUM_TOOL_ROUNDS + 1):
        # No tools are offered in the last round, so the model has to give its answer.
        tools = TOOL_DESCRIPTIONS if round_number < MAXIMUM_TOOL_ROUNDS else None
        message = model.reply(messages, tools)
        calls = message.get("tool_calls")
        if not calls or tools is None:
            break
        calls = calls[:MAXIMUM_TOOLS_PER_ROUND]
        messages.append({**message, "tool_calls": calls})
        for call in calls:
            result = run_tool(call, search, answer)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})

    answer.text = (message.get("content") or "").strip() or "The model did not return an answer. Please try again."
    return answer
