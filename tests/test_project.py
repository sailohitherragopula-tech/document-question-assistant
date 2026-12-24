"""Automatic checks. Run them with: python -m pytest

They use a stand-in for the language model, so they are quick and need no Ollama.
"""

import json
import sys
from pathlib import Path

import pytest

FOLDER = Path(__file__).parent.parent
sys.path.insert(0, str(FOLDER))

from assistant import MAXIMUM_TOOL_ROUNDS, ask  # noqa: E402
from documents import PassageSearch, read_pages, split_into_passages  # noqa: E402
from evaluate import contains, holds_evidence, is_correct  # noqa: E402
from tools import calculate  # noqa: E402

HANDBOOK = FOLDER / "sample_documents" / "college_handbook.md"
QUESTIONS = [
    question
    for name in ("evaluation_questions.json", "final_questions.json")
    for question in json.loads((FOLDER / name).read_text(encoding="utf-8"))
]


@pytest.fixture
def search():
    return PassageSearch(split_into_passages(read_pages(HANDBOOK.name, HANDBOOK.read_bytes())))


class PretendModel:
    """Returns prepared replies in order and remembers what it was sent."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.received = []

    def reply(self, messages, tools=None):
        self.received.append((list(messages), tools))
        return self.replies.pop(0)


def tool_request(name, inputs):
    text = inputs if isinstance(inputs, str) else json.dumps(inputs)
    return {"role": "assistant", "content": "", "tool_calls": [
        {"id": "call_1", "type": "function", "function": {"name": name, "arguments": text}}]}


def test_no_text_is_lost_when_splitting():
    text = " ".join(f"word{number}." for number in range(1000))
    passages = split_into_passages([text])
    assert " ".join(p.text for p in passages) == text
    assert [p.number for p in passages] == list(range(1, len(passages) + 1))


def test_search_finds_the_right_topic(search):
    assert search.find("late library book charge")[0].heading == "Library"
    assert search.find("zebra xylophone") == []


def test_every_evidence_sentence_is_inside_one_passage(search):
    for item in QUESTIONS:
        if item["facts"]:
            assert holds_evidence(item, search.passages), item["question"]


@pytest.mark.parametrize("expression, expected", [
    ("7 * 2 + 3 * 5", 29), ("42,000 * 0.5", 21000), ("-(4 + 6) / 4", -2.5),
])
def test_calculator(expression, expected):
    assert calculate(expression) == expected


@pytest.mark.parametrize("expression", ["__import__('os')", "open('x')", "9**9**9", "True + 1", "1 +"])
def test_calculator_refuses_everything_else(expression):
    with pytest.raises((ValueError, SyntaxError)):
        calculate(expression)


def test_tool_result_is_sent_back_to_the_model(search):
    model = PretendModel(
        tool_request("calculator", {"expression": "3800 * 5"}),
        {"role": "assistant", "content": "It is 19000 rupees [99]."},
    )
    answer = ask("What is the mess fee for 5 months?", search, model)
    assert model.received[1][0][-1] == {"role": "tool", "tool_call_id": "call_1", "content": "19000"}
    assert answer.text == "It is 19000 rupees [99]."
    assert answer.cited == []  # passage 99 was never shown, so it is not accepted as a source


def test_new_search_results_can_be_cited(search):
    target = search.find("bus pass", 1)[0]
    model = PretendModel(
        tool_request("search_document", {"query": "bus pass"}),
        {"role": "assistant", "content": f"200 rupees [{target.number}]."},
    )
    assert ask("library", search, model).cited == [target]


@pytest.mark.parametrize("request_message", [
    tool_request("calculator", "not json"), tool_request("calculator", {}),
    tool_request("calculator", {"expression": "1/0"}), tool_request("delete_files", {}),
])
def test_bad_tool_requests_do_not_crash(search, request_message):
    model = PretendModel(request_message, {"role": "assistant", "content": "Done."})
    assert ask("library", search, model).text == "Done."


def test_model_that_never_stops_using_tools_is_stopped(search):
    endless = tool_request("calculator", {"expression": "1+1"})
    model = PretendModel(*[endless] * (MAXIMUM_TOOL_ROUNDS + 1))
    assert "did not return an answer" in ask("library", search, model).text
    assert model.received[-1][1] is None


def test_many_requests_in_one_round_are_limited(search):
    message = tool_request("calculator", {"expression": "1+1"})
    message["tool_calls"] *= 45
    model = PretendModel(message, {"role": "assistant", "content": "Done."})
    assert len(ask("library", search, model).steps) == 3
    assert len(model.received[1][0][2]["tool_calls"]) == 3


def test_scoring():
    assert contains("You will get back 21000.0 rupees.", "21000")
    assert contains("It costs 19,000 rupees.", "19000")
    assert not contains("within 15 days", "5")
    assert not contains("9.05", "9.0")
    assert contains("It is 9.0.", "9.0")
    assert is_correct({"facts": [["no", "not"]]}, "No, they are not allowed.")
    assert not is_correct({"facts": [["no", "not"]]}, "I could not find this in the document.")
    missing = {"facts": []}
    assert is_correct(missing, "I could not find this in the document.")
    assert is_correct(missing, "The passages do not mention a gym.")
    assert is_correct(missing, "None of the provided passages contain information about it.")
    assert not is_correct(missing, "The membership costs 500 rupees.")
