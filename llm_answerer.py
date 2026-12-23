"""Optional AI answer step. Off by default.

Works with any OpenAI-compatible chat completions endpoint (OpenAI, Groq,
OpenRouter, Together, a local Ollama or vLLM server, and others). Everything
is read from environment variables, see .env.example. Standard library only.

The model only sees the passages that retrieval already chose. It must reply
with JSON: whether the passages cover the question, a short answer, and
quotes copied from the passages. The answer is shown only if every quote
appears word for word in a passage. If not, or if the call fails, the caller
falls back to the free extractive answer."""
from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Callable

DEFAULT_PROMPT = (
    "You answer questions using ONLY the passages provided. "
    "If the passages do not answer the question, set covered to false. "
    "Never use outside knowledge and never guess. "
    'Reply with JSON only: {"covered": true|false, "answer": "<2-4 plain sentences>", '
    '"quotes": ["<exact sentence copied from a passage>", ...]}. '
    "Every quote must be copied exactly from a passage, character for character."
)


class NotCovered(Exception):
    """The model says the passages do not answer the question."""


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _http_post(url: str, headers: dict, body: dict, timeout: float) -> dict:
    req = urllib.request.Request(url, json.dumps(body).encode(), headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


class LLMAnswerer:
    def __init__(self, base_url: str, model: str, api_key: str = "", system_prompt: str = "",
                 timeout: float = 20.0, post: Callable[[str, dict, dict, float], dict] = _http_post):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.api_key, self.timeout, self._post = model, api_key, timeout, post
        self.system_prompt = system_prompt or DEFAULT_PROMPT

    @classmethod
    def from_env(cls, env=os.environ) -> "LLMAnswerer | None":
        base, model = env.get("GUIDE_AI_BASE_URL", "").strip(), env.get("GUIDE_AI_MODEL", "").strip()
        if not base or not model:
            return None  # not configured: stay free and retrieval-only
        return cls(base, model, env.get("GUIDE_AI_API_KEY", ""), env.get("GUIDE_AI_PROMPT", ""),
                   float(env.get("GUIDE_AI_TIMEOUT", "20")))

    def compose(self, question: str, passages) -> str:
        context = "\n\n".join(f"[{i + 1}] {p.text}" for i, p in enumerate(passages))
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        body = {"model": self.model, "temperature": 0, "messages": [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"Passages:\n{context}\n\nQuestion: {question}"}]}
        reply = self._post(self.url, headers, body, self.timeout)
        text = reply["choices"][0]["message"]["content"]
        match = re.search(r"\{.*\}", text, re.S)
        data = json.loads(match.group(0)) if match else {}
        if data.get("covered") is False:
            raise NotCovered()
        answer, quotes = str(data.get("answer", "")).strip(), data.get("quotes") or []
        haystack = _norm(" ".join(p.text for p in passages))
        if not answer or not quotes or not all(_norm(str(q)) in haystack for q in quotes):
            raise ValueError("answer or quotes could not be verified against the passages")
        refs = ", ".join(dict.fromkeys(f"{p.title}, section: {p.heading or 'intro'}" for p in passages))
        return answer + "\n\n" + "\n".join(f"> {q}" for q in quotes) + f"\n[{refs}]"
