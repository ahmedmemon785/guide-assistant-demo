"""Guide assistant: answers only from a folder of guides, cites the source,
says "I don't know" when retrieval is weak, and hands billing/contract
questions to a human. Pure standard library, no API calls, no cost."""
from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from llm_answerer import LLMAnswerer, NotCovered

CONTACT = "https://integrationdoctor.com/contact"

STOPWORDS = set(
    "a an and are as at be but by can do does for from has have how i if in is it its my of on or our "
    "so that the their then there these they this to was we what when where which who why will with "
    "you your not no into than too very just about after before again any all each more most other "
    "some such only own same should would could been being were also get got use used using".split()
)

# Questions in these areas never go to the retrieval answer: a person decides.
HUMAN_ONLY = re.compile(
    r"\b(how much (does|do|would|will) .{0,40}(cost|charge)|how much (do|would) you|"
    r"(would|do|will) you charge|your (price|pricing|rates?|fees?|quote|availability)|"
    r"quote|hire (you|ahmed|your team)|are you available|"
    r"refund on my|your invoice|my invoice with|billing terms|your terms|nda|discount|"
    r"(sign|draft|send) (a|the) contract)\b",
    re.I,
)  # buying intent only: "refund webhook" or "invoice.payment_failed" are real troubleshooting questions


def stem(word: str) -> str:
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [stem(w) for w in words if w not in STOPWORDS and len(w) > 1]


@dataclass
class Chunk:
    doc: str
    url: str
    title: str
    heading: str
    text: str


def load_chunks(corpus_dir: Path, max_words: int = 110) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(corpus_dir.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        url = raw.splitlines()[0].removeprefix("url: ").strip()
        title, heading, buf = path.stem, "", []

        def flush():
            words = " ".join(buf).split()
            for i in range(0, len(words), max_words):
                piece = " ".join(words[i : i + max_words])
                if len(piece.split()) >= 12:
                    chunks.append(Chunk(path.stem, url, title, heading, piece))

        for line in raw.splitlines()[1:]:
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## ") or line.startswith("### "):
                flush()
                buf = []
                heading = line.lstrip("# ").strip()
            elif re.fullmatch(r"(By .*|[A-Z][a-z]+ \d{1,2}, \d{4}|\d+ min read)", line.strip()) \
                    or "shown to identify the tool" in line:
                continue  # byline, date, read time and trademark notice are not answers
            elif line.strip():
                buf.append(line.strip())
        flush()
    return chunks


class BM25:
    TITLE_BONUS = 1.5
    HEAD_BONUS = 0.5

    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        # Titles and headings are searched too: they carry the topic words.
        self.docs = [tokenize(f"{c.title} {c.heading} {c.text}") for c in chunks]
        # Query words that appear in a guide's title or section heading are a
        # strong sign the guide is about that topic, so they get a bonus.
        self.titles = [set(tokenize(c.title)) for c in chunks]
        self.heads = [set(tokenize(c.heading)) for c in chunks]
        self.avg = sum(len(d) for d in self.docs) / len(self.docs)
        df: dict[str, int] = {}
        for d in self.docs:
            for t in set(d):
                df[t] = df.get(t, 0) + 1
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = []
        for d in self.docs:
            counts: dict[str, int] = {}
            for t in d:
                counts[t] = counts.get(t, 0) + 1
            self.tf.append(counts)

    def search(self, query: str, k: int = 3):
        terms = tokenize(query)
        scored = []
        for i, counts in enumerate(self.tf):
            length = len(self.docs[i])
            score = 0.0
            for t in terms:
                f = counts.get(t, 0)
                if f:
                    score += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg))
            if score > 0:
                for t in set(terms):
                    if t in self.titles[i]:
                        score += self.TITLE_BONUS * self.idf.get(t, 0)
                    if t in self.heads[i]:
                        score += self.HEAD_BONUS * self.idf.get(t, 0)
                scored.append((score, i))
        scored.sort(reverse=True)
        return terms, [(s, self.chunks[i], self.tf[i]) for s, i in scored[:k]]


@dataclass
class Answer:
    kind: str  # "answer", "unknown", "human"
    text: str
    sources: list[str]
    confidence: float = 0.0


class Answerer(Protocol):
    """The model layer. Swap this class to put an LLM behind the same
    retrieval and the same refusal rules (see README)."""

    def compose(self, question: str, passages: list[Chunk]) -> str: ...


class ExtractiveAnswerer:
    """Zero-cost default: quote the best passages instead of generating text."""

    def compose(self, question: str, passages: list[Chunk]) -> str:
        return "\n\n".join(f"{p.text}  [{p.title}, section: {p.heading or 'intro'}]" for p in passages)


class Assistant:
    # A question is answered only if enough of its meaningful words appear in
    # the best passage. Tuned on questions.json (see eval.py).
    MIN_COVERAGE = 0.5
    MIN_SCORE = 3.0
    MAX_UNKNOWN = 0.25

    def __init__(self, corpus_dir: Path, answerer: Answerer | None = None):
        self.index = BM25(load_chunks(corpus_dir))
        self.answerer = answerer or LLMAnswerer.from_env() or ExtractiveAnswerer()

    def ask(self, question: str) -> Answer:
        if HUMAN_ONLY.search(question):
            return Answer("human", "That one needs a person (pricing, billing or contract). "
                          f"Please ask here: {CONTACT}", [])
        terms, hits = self.index.search(question, k=3)
        if not hits or not terms:
            return Answer("unknown", "I don't know. This isn't covered in the guides. "
                          f"You can ask a person here: {CONTACT}", [])
        score, top, counts = hits[0]
        unique = set(terms)
        coverage = sum(1 for t in unique if t in counts) / len(unique)
        # Words that appear nowhere in the guides (a vendor or product they
        # never mention) are a strong sign the question is out of scope.
        unknown = sum(1 for t in unique if t not in self.index.idf) / len(unique)
        if score < self.MIN_SCORE or coverage < self.MIN_COVERAGE or unknown >= self.MAX_UNKNOWN:
            return Answer("unknown", "I don't know. This isn't covered in the guides. "
                          f"You can ask a person here: {CONTACT}", [], coverage)
        passages = [h[1] for h in hits[:2] if h[0] >= 0.6 * score]
        sources = list(dict.fromkeys(p.url for p in passages))
        try:
            text = self.answerer.compose(question, passages)
        except NotCovered:
            return Answer("unknown", "I don't know. This isn't covered in the guides. "
                          f"You can ask a person here: {CONTACT}", [], coverage)
        except Exception:
            # Model unreachable or its answer failed the quote check: stay free and safe.
            text = ExtractiveAnswerer().compose(question, passages)
        return Answer("answer", text, sources, coverage)

    def export_index(self, path: Path) -> None:
        """Write the chunks for the static browser demo (same retrieval in JS)."""
        data = [c.__dict__ for c in self.index.chunks]
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    corpus = Path(__file__).parent / "corpus"
    bot = Assistant(corpus)
    if len(sys.argv) > 1:
        questions = [" ".join(sys.argv[1:])]
    else:
        questions = iter(lambda: input("ask> "), "")
    for q in questions:
        a = bot.ask(q)
        print(f"\n[{a.kind}] {a.text}")
        for s in a.sources:
            print(f"source: {s}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
