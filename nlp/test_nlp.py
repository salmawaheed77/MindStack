"""NLP tests (no model file needed). Run: python3 -m unittest nlp.test_nlp -v
Real model: MINDSTACK_REAL_MODEL=1 python3 -m unittest nlp.test_nlp -v
"""
import os
import unittest
from unittest import mock

from nlp import intent, rules
from nlp.schema import ACTIONS, JSON_SCHEMA, validate


class RulesTest(unittest.TestCase):
    def check(self, text, expected):
        self.assertEqual(rules.match(text), expected, text)

    def test_english(self):
        self.check("turn up the volume", {"action": "volume_up"})
        self.check("Please lower the volume", {"action": "volume_down"})
        self.check("mute", {"action": "volume_mute"})
        self.check("turn off wifi", {"action": "wifi_off"})
        self.check("what time is it", {"action": "get_date_time"})
        self.check("open the calculator", {"action": "open_application", "target": "calculator"})
        self.check("close firefox", {"action": "close_application", "target": "firefox"})

    def test_bare_verbs_do_not_match(self):
        self.assertIsNone(rules.match("turn on"))
        self.assertIsNone(rules.match("raise"))
    def test_negation_goes_to_model(self):
        self.assertIsNone(rules.match("don't turn up the volume"))

    def test_dangerous_actions_never_by_rules(self):
        for text in ("shutdown", "shut down the computer", "restart", "delete notes.txt", "logout"):
            self.assertIsNone(rules.match(text), text)

    def test_long_text_goes_to_model(self):
        self.assertIsNone(rules.match("please could you maybe turn up the volume a little bit more"))


class SchemaTest(unittest.TestCase):
    def test_every_action_is_in_the_json_schema(self):
        self.assertEqual(set(JSON_SCHEMA["properties"]["action"]["enum"]), set(ACTIONS) | {"unknown"})

    def test_schema_matches_executor(self):
        from executor.executor import HANDLERS
        self.assertEqual(set(ACTIONS), set(HANDLERS))

    def test_valid_action_is_cleaned(self):
        out = validate({"action": "create_file", "path": " a.txt ", "confirmed": True, "command": "rm -rf /"})
        self.assertEqual(out, {"action": "create_file", "path": "a.txt"})

    def test_missing_required_field_is_unknown(self):
        self.assertEqual(validate({"action": "delete_file"}), {"action": "unknown"})
        self.assertEqual(validate({"action": "move_file", "source": "a"}), {"action": "unknown"})

    def test_garbage(self):
        for bad in (None, "text", [], {"action": "rm_rf"}, {"action": 5}):
            self.assertEqual(validate(bad), {"action": "unknown"})

    def test_limit_range(self):
        self.assertEqual(validate({"action": "get_processes", "limit": 5}), {"action": "get_processes", "limit": 5})
        self.assertEqual(validate({"action": "get_processes", "limit": 999}), {"action": "get_processes"})


class IntentTest(unittest.TestCase):
    def test_rule_path_does_not_touch_model(self):
        with mock.patch.object(intent._backend, "generate", side_effect=AssertionError("model called")):
            self.assertEqual(intent.understand("turn up the volume"), {"action": "volume_up"})

    def test_model_path_is_validated(self):
        fake = {"action": "delete_file", "path": "notes.txt", "confirmed": True}
        with mock.patch.object(intent._backend, "generate", return_value=fake):
            self.assertEqual(intent.understand("remove the file notes.txt"),
                             {"action": "delete_file", "path": "notes.txt"})

    def test_bad_model_output_is_unknown(self):
        with mock.patch.object(intent._backend, "generate", return_value=None):
            self.assertEqual(intent.understand("blah blah blah"), {"action": "unknown"})

    def test_non_english_is_ignored_without_model(self):
        with mock.patch.object(intent._backend, "generate", side_effect=AssertionError("model called")):
            self.assertEqual(intent.understand("\u0627\u0631\u0641\u0639"), {"action": "unknown"})

    def test_empty_and_huge_input(self):
        self.assertEqual(intent.understand(""), {"action": "unknown"})
        self.assertEqual(intent.understand("x" * 5000), {"action": "unknown"})


@unittest.skipUnless(os.environ.get("MINDSTACK_REAL_MODEL") == "1", "set MINDSTACK_REAL_MODEL=1 to run")
class RealModelTest(unittest.TestCase):
    CASES = [
        ("create a folder called College", {"action": "create_folder", "path": "College"}),
        ("search google for python tutorials", {"action": "google_search", "query": "python tutorials"}),
        ("delete the file notes.txt", {"action": "delete_file", "path": "notes.txt"}),
        ("tell me a joke", {"action": "unknown"}),
    ]

    def test_cases(self):
        for text, expected in self.CASES:
            self.assertEqual(intent.understand(text), expected, text)


if __name__ == "__main__":
    unittest.main()
