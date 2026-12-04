import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

from thompson_search import compile_regex

ROOT = Path(__file__).resolve().parent


class ThompsonTests(unittest.TestCase):
    def test_paper_pattern(self):
        nfa = compile_regex("a(b|c)*d")
        for text in ("ad", "abd", "acd", "abccd"):
            self.assertTrue(nfa.fullmatch(text), text)
        for text in ("abxd", "abc", "bad", "zzabccdzz"):
            self.assertFalse(nfa.fullmatch(text), text)
        self.assertEqual(nfa.search_ends("zzabccdzz"), [7])

    def test_multiple_and_overlapping_ends(self):
        self.assertEqual(compile_regex("aba").search_ends("ababa"), [3, 5])
        self.assertEqual(compile_regex("a|aa").search_ends("aaa"), [1, 2, 3])

    def test_epsilon_with_loops_terminates(self):
        self.assertEqual(compile_regex("(a*)*").search_ends("baa"), [0, 1, 2, 3])
        self.assertTrue(compile_regex("(ε|a)*").fullmatch("aaaa"))
        self.assertEqual(compile_regex("").search_ends("abc"), [0, 1, 2, 3])

    def test_literal_escape(self):
        self.assertTrue(compile_regex(r"a\|b").fullmatch("a|b"))
        self.assertTrue(compile_regex(r"\ε").fullmatch("ε"))
        self.assertTrue(compile_regex(r"\*").fullmatch("*"))

    def test_precedence(self):
        self.assertTrue(compile_regex("ab|c*").fullmatch("ccc"))
        self.assertTrue(compile_regex("ab|c*").fullmatch("ab"))
        self.assertFalse(compile_regex("ab|c*").fullmatch("abc"))
        self.assertTrue(compile_regex("a(b|c)d").fullmatch("acd"))

    def test_invalid_patterns(self):
        for pattern in ("(", ")", "()", "|a", "a|", "a||b", "*a", "a**", "a[b]", "a\\", "a+"):
            with self.subTest(pattern=pattern):
                with self.assertRaises(ValueError):
                    compile_regex(pattern)

    def test_against_independent_reference(self):
        patterns = ("", "a", "ab", "a*", "a|b", "ab|c*", "(a|b)*c",
                    "a(b|c)*", "(ab|ba)*", "(a*)*", "(a|ε)b", "(ab)*a",
                    "a(bc|c)*", "(a|b)(a|b)", "((a|c)b)*c", "abc|cab",
                    "(c|ab)*b", "(a*b*)*", "(ε|a)*")
        texts = ("".join(s) for n in range(5) for s in itertools.product("abc", repeat=n))
        cases = list(texts)
        for pattern in patterns:
            nfa = compile_regex(pattern)
            oracle = re.compile(pattern.replace("ε", "(?:)"))
            for text in cases:
                expected = [end for end in range(len(text) + 1)
                            if any(oracle.fullmatch(text[start:end]) is not None
                                   for start in range(end + 1))]
                self.assertEqual(nfa.search_ends(text), expected, (pattern, text))
                self.assertEqual(nfa.fullmatch(text), oracle.fullmatch(text) is not None,
                                 (pattern, text))

    def test_cli_and_documented_examples(self):
        rows = json.loads((ROOT / "examples" / "cases.json").read_text(encoding="utf-8"))
        for row in rows:
            cmd = [sys.executable, str(ROOT / "thompson_search.py"), row["pattern"], row["text"]]
            if row.get("fullmatch"):
                cmd.append("--fullmatch")
            result = subprocess.run(cmd, text=True, capture_output=True, check=True)
            self.assertEqual(json.loads(result.stdout), row["expected"])
        invalid = subprocess.run([sys.executable, str(ROOT / "thompson_search.py"), "a|", "a"],
                                 text=True, capture_output=True)
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("Missing final expression", invalid.stderr)


if __name__ == "__main__":
    unittest.main()

