"""Run questions.json through the assistant and report accuracy.
The questions were written from the guide topics, not from real support
tickets, so treat the numbers as a smoke test, not a production metric."""
import json
import sys
from pathlib import Path

from assistant import Assistant

here = Path(__file__).parent
bot = Assistant(here / "corpus")
name = sys.argv[1] if len(sys.argv) > 1 else "questions.json"
cases = json.loads((here / name).read_text())
failures = []
tally = {"answer_ok": 0, "answer_total": 0, "refuse_ok": 0, "refuse_total": 0, "human_ok": 0, "human_total": 0}
for c in cases:
    a = bot.ask(c["q"])
    exp = c["expect"]
    if exp == "HUMAN":
        tally["human_total"] += 1
        ok = a.kind == "human"
        tally["human_ok"] += ok
    elif exp == "NOT_HUMAN":
        ok = a.kind != "human"
        tally["answer_total"] += 0
    elif exp is None:
        tally["refuse_total"] += 1
        ok = a.kind == "unknown"
        tally["refuse_ok"] += ok
    else:
        tally["answer_total"] += 1
        ok = a.kind == "answer" and any(exp in s for s in a.sources[:1])
        tally["answer_ok"] += ok
    if not ok:
        failures.append((c["q"], exp, a.kind, a.sources))
print(f"answerable, right guide cited first: {tally['answer_ok']}/{tally['answer_total']}")
print(f"out of scope, correctly says 'I don't know': {tally['refuse_ok']}/{tally['refuse_total']}")
print(f"pricing/billing/contract, handed to a human: {tally['human_ok']}/{tally['human_total']}")
for f in failures:
    print("FAIL:", f)
sys.exit(1 if failures else 0)
