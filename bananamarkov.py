#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
from collections import defaultdict
from pathlib import Path

START = "__START__"
END = "__END__"
TOKEN_RE = re.compile(r"[A-Za-z0-9']+|[.,!?;:()-]")
TEXT_EXTENSIONS = {".txt", ".md", ".py", ".json", ".yaml", ".yml", ".csv", ".log"}
WORD_RE = re.compile(r"[A-Za-z0-9']+$")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text)


def untokenize(tokens: list[str]) -> str:
    pieces: list[str] = []
    tight_right = {".", ",", "!", "?", ";", ":", ")"}
    tight_left = {"("}
    for token in tokens:
        if not pieces:
            pieces.append(token)
            continue
        if token in tight_right:
            pieces[-1] += token
        elif token in tight_left:
            pieces.append(token)
        else:
            pieces.append(f" {token}")
    return "".join(pieces)


def read_pdf(path: Path) -> str:
    result = subprocess.run(
        ["pdftotext", str(path), "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"pdftotext failed for {path}")
    return result.stdout


def read_source(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return read_pdf(path)
    if suffix in TEXT_EXTENSIONS or not suffix:
        return path.read_text(encoding="utf-8", errors="replace")
    return path.read_text(encoding="utf-8", errors="replace")


class BananaMarkov:
    def __init__(self) -> None:
        self.transitions: dict[tuple[str, str], list[str]] = defaultdict(list)

    def train(self, text: str) -> None:
        tokens = tokenize(text)
        if not tokens:
            return
        sequence = [START, START, "banana", *tokens, END]
        for index in range(len(sequence) - 2):
            key = (sequence[index], sequence[index + 1])
            self.transitions[key].append(sequence[index + 2])

    def generate(self, words: int = 30, seed: int | None = None) -> str:
        if not self.transitions:
            raise ValueError("Cannot generate text from an empty model")
        rng = random.Random(seed)
        current = (START, START)
        output: list[str] = []

        for _ in range(max(words, 1) * 3):
            choices = self.transitions.get(current)
            if not choices:
                current = (START, START)
                continue
            next_token = rng.choice(choices)
            if next_token == END:
                if output:
                    break
                current = (START, START)
                continue
            output.append(next_token)
            if len(output) >= words:
                break
            current = (current[1], next_token)

        output = self.apply_banana(output, rng)
        return untokenize(output)

    def apply_banana(self, tokens: list[str], rng: random.Random) -> list[str]:
        if not tokens:
            return ["banana"]

        word_indexes = [
            index for index, token in enumerate(tokens) if WORD_RE.match(token)
        ]
        if not word_indexes:
            insert_at = rng.randrange(len(tokens) + 1)
            tokens.insert(insert_at, "banana")
            return tokens

        replacement_count = max(1, min(len(word_indexes), len(word_indexes) // 5 or 1))
        for index in rng.sample(word_indexes, k=replacement_count):
            tokens[index] = "banana"

        if rng.random() < 0.5:
            insert_at = rng.randrange(len(tokens) + 1)
            tokens.insert(insert_at, "banana")

        if "banana" not in {token.lower() for token in tokens}:
            tokens[rng.choice(word_indexes)] = "banana"
        return tokens


def load_inputs(paths: list[Path], inline_text: list[str]) -> str:
    chunks: list[str] = []
    chunks.extend(inline_text)
    for path in paths:
        chunks.append(read_source(path))
    combined = "\n".join(chunk for chunk in chunks if chunk.strip())
    if not combined.strip():
        raise ValueError("No training text provided")
    return combined


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Train a Markov chain on arbitrary text and always say banana."
    )
    parser.add_argument("--input", action="append", default=[], help="Input file path")
    parser.add_argument("--text", action="append", default=[], help="Inline training text")
    parser.add_argument("--words", type=int, default=30, help="Approximate output length")
    parser.add_argument("--seed", type=int, help="Random seed for repeatable output")
    parser.add_argument("--json", action="store_true", help="Emit JSON metadata")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    paths = [Path(item).resolve() for item in args.input]
    training_text = load_inputs(paths, args.text)

    model = BananaMarkov()
    model.train(training_text)
    generated = model.generate(words=args.words, seed=args.seed)

    if args.json:
        print(
            json.dumps(
                {
                    "inputs": [str(path) for path in paths],
                    "word_target": args.words,
                    "output": generated,
                    "contains_banana": "banana" in generated.lower(),
                },
                indent=2,
            )
        )
    else:
        print(generated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
