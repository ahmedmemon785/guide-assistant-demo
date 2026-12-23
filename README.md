# Guide assistant demo

A small support assistant that **answers only from a set of guides**, shows the source for every answer, says "I don't know" when the guides don't cover the question, and hands pricing, billing and contract questions to a person.

It is a working example of the retrieval and refusal rules a help-center chatbot needs, built so it costs nothing to run by default: no AI model, no API key, no server. An AI answer step is optional (see below).

Corpus: the 22 public guides on [integrationdoctor.com](https://integrationdoctor.com) (the author's own site).
Built by [Ahmed Memon](https://www.digisysalpha.com) with Claude Code under his direction.

## Try it

```bash
python3 assistant.py "Stripe says no signatures found matching the expected signature"   # CLI
python3 eval.py            # accuracy on questions.json
python3 eval.py heldout.json
python3 -m unittest        # rule tests
node parity_test.js        # browser engine gives the same answers as the Python one
```

Live demo: https://ahmedmemon785.github.io/guide-assistant-demo/ (static page `docs/index.html`; retrieval runs in the page, so hosting is free).

## How it avoids made-up answers

1. **Quote, don't generate.** The default answerer returns passages from the guides, so it cannot invent anything. Every answer carries its source URL.
2. **Refuse when retrieval is weak.** It answers only if the best passage scores high enough, covers at least half of the question's meaningful words, and the question does not contain words that appear nowhere in the guides (an unknown vendor, for example). Otherwise it says it doesn't know.
3. **Humans own the sensitive topics.** Pricing, billing, refunds, contracts and similar questions are never answered from retrieval.
4. **A test set that includes traps.** `questions.json` has out-of-scope and near-topic questions that must be refused.

## Results (honest version)

| Set | Answerable: right guide cited first | Out of scope: refused | Pricing/contract: to a human |
|---|---|---|---|
| `questions.json` (used while tuning) | 19/22 | 8/8 | 4/4 |
| `heldout.json`, first run before tuning on it | 5/8 | 2/5 | 0/1 |
| `heldout.json`, after two general fixes made after seeing its failures | 5/8 | 5/5 | 1/1 |

- The questions were written by the author from the guide topics. They are **not real support tickets**, so this is a smoke test, not a production metric.
- The second held-out row is no longer a clean test, because the fixes (an unknown-word rule and extra pricing phrases) were made after seeing those failures. The first run is the honest number: 5/8 answerable, 2/5 refused.
- A reviewer found that the first human-handoff rule sent real troubleshooting questions ("refund webhook runs twice", "invoice.payment_failed webhook not firing") to a person. The rule now matches buying intent only, and both questions are in `heldout.json` and the unit tests.
- Where it still misses: guides on neighbouring topics (two WooCommerce checkout guides, two n8n guides) compete for the top spot, and the right guide is often second. A real deployment would add an embedding re-ranker or an LLM re-ranker.

## Limits

- Extractive: it quotes passages, so answers read like documentation, not a conversation.
- **Not built here:** logged-in permissions (a real build calls the product's API as the signed-in user), a real ticket system (unanswered questions link to a contact page instead), cost caps and rate limits (no model, so nothing to cap yet), an admin page.
- The live site integrationdoctor.com runs a separate, hosted version with an AI model. This repo is the retrieval part plus the optional step below.

## Optional: add your own AI model

Off by default. To turn it on, set environment variables (copy `.env.example`). Any OpenAI-compatible chat endpoint works: OpenAI, Groq, OpenRouter, Together, or a local Ollama or vLLM server.

```bash
export GUIDE_AI_BASE_URL=https://api.groq.com/openai/v1
export GUIDE_AI_MODEL=<your model name>
export GUIDE_AI_API_KEY=<your key>
python3 assistant.py "Stripe says no signatures found matching the expected signature"
```

`GUIDE_AI_PROMPT` replaces the instructions sent to the model, and `GUIDE_AI_TIMEOUT` sets the timeout in seconds. If the base URL or model is empty, nothing changes and no network call is made.

The safety rules stay in front of the model:

- Retrieval, the unknown-word check and the human handoff run first. The model is never called for out-of-scope or pricing questions.
- The model sees only the retrieved passages. It must return JSON: `covered`, a short `answer`, and `quotes`.
- The answer is shown only if every quote appears word for word in a passage. If a quote is invented, the call fails or the output is not valid JSON, the assistant falls back to the free extractive answer.
- If the model says the passages don't cover the question, the answer is "I don't know".

The offline tests cover these paths with a fake model (`python3 -m unittest`). The model step has not been run against a real provider in this repo, and the quote check proves the quotes are real, not that the short answer is correct.

## Refresh the corpus

```bash
python3 build_corpus.py        # re-download the guides into corpus/
python3 -c "from pathlib import Path; from assistant import Assistant; Assistant(Path('corpus')).export_index(Path('docs/index.json'))"
```

The guide text belongs to the author; the code is MIT licensed.
