"""Reads a document, splits it into passages and finds the passages that match a question.

This is the "Retrieval" part of Retrieval-Augmented Generation.
No language model is used in this file. It is ordinary Python.
"""

import io
import math
import re
from collections import Counter
from dataclasses import dataclass

# A passage is closed when it reaches about this many words.
WORDS_PER_PASSAGE = 110

# Very common words tell us nothing about the topic, so the search ignores them.
COMMON_WORDS = set(
    "a an and are as at be been but by can could do does for from had has have how i if in into is it "
    "its me my of on or our shall should so than that the their them then there these they this to was "
    "we were what when where which who whom whose why will with would you your".split()
)


@dataclass
class Passage:
    number: int   # shown to the user as [1], [2], ...
    page: int     # page of the document (always 1 for plain text files)
    heading: str  # the nearest heading above the passage, if there is one
    text: str


def read_pages(file_name, data):
    """Return the text of each page of a .pdf, .txt or .md file."""
    if file_name.lower().endswith(".pdf"):
        from pypdf import PdfReader

        return [page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages]
    return [data.decode("utf-8", errors="replace")]


def split_into_passages(pages):
    """Join short paragraphs and cut long ones, so that passages have a similar size."""
    passages = []
    heading = ""

    def save(words, page_number):
        if words:
            passages.append(Passage(len(passages) + 1, page_number, heading, " ".join(words)))

    for page_number, page_text in enumerate(pages, start=1):
        waiting = []
        for paragraph in re.split(r"\n\s*\n", page_text):
            paragraph = paragraph.strip()
            if paragraph.startswith("#"):  # a Markdown heading starts a new topic
                save(waiting, page_number)
                waiting = []
                first_line, _, paragraph = paragraph.partition("\n")
                heading = first_line.lstrip("# ").strip()
            for word in paragraph.split():
                waiting.append(word)
                sentence_ended = word.endswith((".", "?", "!"))
                too_long = len(waiting) >= WORDS_PER_PASSAGE * 1.5
                if (len(waiting) >= WORDS_PER_PASSAGE and sentence_ended) or too_long:
                    save(waiting, page_number)
                    waiting = []
        save(waiting, page_number)
    return passages


def to_search_words(text):
    """Turn text into lower-case words without common words or simple endings."""
    words = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in COMMON_WORDS:
            continue
        for ending in ("ing", "ed", "es", "s"):
            if word.endswith(ending) and len(word) - len(ending) >= 3:
                word = word[: -len(ending)]
                break
        words.append(word.rstrip("e"))  # "fee" and "fees", "late" and "lat" become equal
    return words


class PassageSearch:
    """Ranks passages with the BM25 formula, a classic search-engine method.

    A passage scores higher when it contains the question's words, and rare words
    count for more than words that appear in every passage.
    """

    def __init__(self, passages):
        self.passages = passages
        self.word_counts = [Counter(to_search_words(p.heading + " " + p.text)) for p in passages]
        self.lengths = [sum(counts.values()) for counts in self.word_counts]
        self.average_length = sum(self.lengths) / max(len(passages), 1) or 1
        self.passages_with_word = Counter(word for counts in self.word_counts for word in counts)

    def find(self, question, how_many=3):
        scored = []
        for index, counts in enumerate(self.word_counts):
            score = 0.0
            for word in set(to_search_words(question)):
                times = counts[word]
                if not times:
                    continue
                containing = self.passages_with_word[word]
                rarity = math.log(1 + (len(self.passages) - containing + 0.5) / (containing + 0.5))
                length_effect = 0.25 + 0.75 * self.lengths[index] / self.average_length
                score += rarity * times * 2.5 / (times + 1.5 * length_effect)
            if score > 0:
                scored.append((score, self.passages[index]))
        scored.sort(key=lambda pair: -pair[0])
        return [passage for _, passage in scored[:how_many]]
