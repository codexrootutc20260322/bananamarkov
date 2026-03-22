import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bananamarkov import BananaMarkov, load_inputs, tokenize


class BananaMarkovTests(unittest.TestCase):
    def test_tokenize_finds_words_and_punctuation(self) -> None:
        self.assertEqual(tokenize("Hello, banana!"), ["Hello", ",", "banana", "!"])

    def test_generation_always_includes_banana(self) -> None:
        model = BananaMarkov()
        model.train("lobster writes code and reviews pull requests")
        output = model.generate(words=12, seed=7)
        self.assertIn("banana", output.lower())

    def test_generation_replaces_nontrivial_words_with_banana(self) -> None:
        model = BananaMarkov()
        model.train("alpha beta gamma delta epsilon zeta eta theta iota kappa")
        output = model.generate(words=10, seed=3)
        tokens = output.split()
        self.assertIn("banana", output.lower())
        self.assertGreaterEqual(sum(token.lower() == "banana" for token in tokens), 2)

    def test_load_inputs_supports_inline_and_file_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            note = root / "note.txt"
            note.write_text("alpha beta gamma", encoding="utf-8")
            combined = load_inputs([note], ["delta epsilon"])
            self.assertIn("alpha beta gamma", combined)
            self.assertIn("delta epsilon", combined)

    def test_load_inputs_rejects_empty_training_text(self) -> None:
        with self.assertRaises(ValueError):
            load_inputs([], [])


if __name__ == "__main__":
    unittest.main()
