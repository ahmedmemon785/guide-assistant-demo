import unittest
from pathlib import Path

from assistant import Assistant

bot = Assistant(Path(__file__).parent / "corpus")


class Rules(unittest.TestCase):
    def test_answer_cites_the_source(self):
        a = bot.ask("Stripe says no signatures found matching the expected signature for payload")
        self.assertEqual(a.kind, "answer")
        self.assertTrue(a.sources and all(s.startswith("https://integrationdoctor.com/blog/") for s in a.sources))

    def test_out_of_scope_says_i_dont_know(self):
        a = bot.ask("What is the capital of France?")
        self.assertEqual((a.kind, a.sources), ("unknown", []))

    def test_vendor_the_guides_never_mention_is_refused(self):
        self.assertEqual(bot.ask("How do I set up Adyen webhooks?").kind, "unknown")

    def test_pricing_and_contract_go_to_a_human(self):
        for q in ("How much does a webhook health check cost?", "I need a quote and a contract"):
            self.assertEqual(bot.ask(q).kind, "human", q)

    def test_troubleshooting_words_are_not_buying_intent(self):
        # "refund" and "invoice" appear in real webhook questions; they must not go to a person.
        for q in ("refund webhook runs twice", "invoice.payment_failed webhook not firing"):
            self.assertNotEqual(bot.ask(q).kind, "human", q)

    def test_empty_question_is_refused(self):
        self.assertEqual(bot.ask("   ").kind, "unknown")


class FakeModel:
    """Stands in for the HTTP call so the AI step is tested offline."""

    def __init__(self, content):
        self.content = content

    def __call__(self, url, headers, body, timeout):
        return {"choices": [{"message": {"content": self.content}}]}


def with_model(content):
    from llm_answerer import LLMAnswerer
    return Assistant(Path(__file__).parent / "corpus",
                     LLMAnswerer("http://x/v1", "m", post=FakeModel(content)))


Q = "Stripe says no signatures found matching the expected signature for payload"


class OptionalAI(unittest.TestCase):
    def test_not_configured_means_free_retrieval(self):
        from llm_answerer import LLMAnswerer
        self.assertIsNone(LLMAnswerer.from_env({}))

    def test_configured_from_env(self):
        from llm_answerer import LLMAnswerer
        m = LLMAnswerer.from_env({"GUIDE_AI_BASE_URL": "http://h/v1", "GUIDE_AI_MODEL": "m"})
        self.assertEqual(m.url, "http://h/v1/chat/completions")

    def test_verified_quote_is_shown(self):
        passage = bot.index.search(Q, k=1)[1][0][1].text
        quote = " ".join(passage.split()[:8])
        a = with_model('{"covered": true, "answer": "Use the raw body.", "quotes": ["%s"]}' % quote).ask(Q)
        self.assertEqual(a.kind, "answer")
        self.assertIn("Use the raw body.", a.text)

    def test_invented_quote_falls_back_to_extractive(self):
        a = with_model('{"covered": true, "answer": "x", "quotes": ["this sentence is not in any guide"]}').ask(Q)
        self.assertEqual(a.kind, "answer")
        self.assertNotIn("this sentence is not in any guide", a.text)

    def test_model_says_not_covered(self):
        self.assertEqual(with_model('{"covered": false}').ask(Q).kind, "unknown")

    def test_broken_model_output_falls_back(self):
        self.assertEqual(with_model("not json").ask(Q).kind, "answer")

    def test_retrieval_refusal_still_comes_first(self):
        # The model is never called for out-of-scope or human-only questions.
        a = with_model('{"covered": true, "answer": "Paris", "quotes": ["Paris"]}')
        self.assertEqual(a.ask("What is the capital of France?").kind, "unknown")
        self.assertEqual(a.ask("how much does a health check cost?").kind, "human")


if __name__ == "__main__":
    unittest.main()
