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


if __name__ == "__main__":
    unittest.main()
