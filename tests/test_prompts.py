import unittest

from src.llm.prompts import SYSTEM_INSTRUCTION


class PromptTests(unittest.TestCase):
    def test_instructs_model_to_omit_source_reference_markers(self):
        self.assertIn("Do not reproduce bracketed footnote", SYSTEM_INSTRUCTION)
        self.assertIn("do not add your own citation markers", SYSTEM_INSTRUCTION)


if __name__ == "__main__":
    unittest.main()
