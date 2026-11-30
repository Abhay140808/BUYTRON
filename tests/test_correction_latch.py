import unittest

from shopping.correction_cues import cue_latch_signal, validate_groups
from shopping.intent import parse
from shopping.state import RequestState
from agent import Agent


class CorrectionCueLatchTests(unittest.TestCase):
    def test_repair_lead_in_stays_latched_through_fillers_until_slot_changes(self):
        state = RequestState()
        words = "mujhe kuch chahiye kameez brand Northweft rang kala naap XL".split()
        for word in words:
            state.observe(word, parse)

        for word in ("ruko", "ab", "yeh", "colour"):
            current, _ = state.observe(word, parse)
            self.assertTrue(state.correction_in_progress, word)
            self.assertEqual(current["filters"].get("colour"), "black")

        current, _ = state.observe("neela", parse)
        self.assertEqual(current["filters"]["colour"], "blue")
        self.assertFalse(current["ambiguous"])
        self.assertFalse(state.correction_in_progress)
        self.assertEqual(state.slots["colour"].provenance, "corrected")
        self.assertIn("CUE_RESOLVED", [event["event"] for event in state.history])

    def test_explicit_nullifier_clears_latch_without_slot_update(self):
        cases = (
            ("wait", "never mind keep my original choice"),
            ("रुको", "रहने दीजिए मेरी पहली पसंद ही रखें"),
            ("ruko", "rehne do meri original choice hi rakho"),
        )
        for activation, release in cases:
            with self.subTest(activation=activation):
                state = RequestState()
                for word in "headphones colour black".split():
                    state.observe(word, parse)
                original = dict(state.intent["filters"])
                original_confidence = state.intent["confidence"]
                state.observe(activation, parse)
                self.assertTrue(state.correction_in_progress)

                for word in release.split():
                    state.observe(word, parse)
                self.assertFalse(state.correction_in_progress)
                self.assertEqual(state.intent["filters"], original)
                self.assertEqual(state.intent["confidence"], original_confidence)
                self.assertIn("CUE_DISMISSED", [event["event"] for event in state.history])

    def test_default_agent_risk_hook_blocks_while_latched(self):
        agent = Agent(None)
        agent._state = RequestState()
        self.assertFalse(agent._defer_commit_for_risk({}))
        agent._state.repair_cue_active = True
        self.assertTrue(agent._defer_commit_for_risk({}))

    def test_generic_i_is_not_a_hard_latch_by_itself(self):
        state = RequestState()
        for word in ("I", "need", "a"):
            state.observe(word, parse)
            self.assertFalse(state.correction_in_progress)
        self.assertIsNone(cue_latch_signal(["I"]))

    def test_repair_and_nullification_vocabulary_covers_each_language(self):
        counts = validate_groups()
        for language in ("en", "hi", "hinglish"):
            total = sum(counts[language].values())
            self.assertGreaterEqual(total, 100, language)
            self.assertGreaterEqual(counts[language]["release"], 25, language)

    def test_hindi_and_hinglish_repair_phrases_replace_instead_of_conflict(self):
        for phrase in (
                "headphones colour black ruko ab yeh colour neela",
                "headphones colour black ek minute colour blue",
                "headphones colour black galti se rang safed",
                "headphones colour black mera matlab tha colour blue",
                "headphones colour black रुको रंग नीला",
                "headphones colour black गलती से रंग सफेद",
        ):
            with self.subTest(phrase=phrase):
                intent = parse(phrase.split())
                self.assertEqual(intent["filters"]["colour"],
                                 "white" if ("सफेद" in phrase or "safed" in phrase)
                                 else "blue")
                self.assertFalse(intent["ambiguous"])
                self.assertFalse(intent["correction_pending"])


if __name__ == "__main__":
    unittest.main()
