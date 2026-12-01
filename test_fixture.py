"""Bounded offline contract tests, including a deterministic seed mutation."""

import ast
import inspect
import io
import json
import unittest
from unittest.mock import patch

from verify_source import verify

# Verify installed provenance before any import executes package code.
PROVENANCE = verify()
import fixture
from mimesis import Locale, Text


class FixtureTests(unittest.TestCase):
    def test_actual_package_and_pinned_callable(self):
        self.assertEqual(PROVENANCE["version"], "21.0.0")
        self.assertIs(fixture.generate.__kwdefaults__["provider_factory"], Text)
        provider = Text(Locale.EN, seed=42)
        self.assertEqual(provider.seed, 42)
        self.assertEqual(provider.locale, "en")
        self.assertEqual(len(provider.words(quantity=3)), 3)

    def test_fresh_runs_identical_and_exact_fields(self):
        first = fixture.generate(seed=42, count=100, locale="en")
        second = fixture.generate(seed=42, count=100, locale="en")
        self.assertEqual(json.loads(json.dumps(first)), second)
        expected = Text(Locale.EN, seed=42)
        for index, record in enumerate(first, 1):
            self.assertEqual(set(record), {"id", "words"})
            self.assertEqual(record["id"], f"doc-{index:04d}")
            self.assertEqual(record["words"], expected.words(quantity=3))
            self.assertTrue(all(isinstance(word, str) for word in record["words"]))

    def test_zero(self):
        self.assertEqual(fixture.generate(seed=42, count=0, locale="en"), [])

    def test_observed_seed_difference_only(self):
        self.assertNotEqual(fixture.generate(seed=42, count=100),
                            fixture.generate(seed=43, count=100))

    def test_invalid_configuration(self):
        bad = [True, False, 1.2, "42", None, [], {}]
        for key in ("seed", "count"):
            for value in bad:
                with self.subTest(key=key, value=value):
                    config = dict(seed=42, count=2, locale="en")
                    config[key] = value
                    with self.assertRaises(ValueError):
                        fixture.generate(**config)
        for count in (-1, 101):
            with self.assertRaises(ValueError):
                fixture.generate(seed=42, count=count)
        for locale in ("fr", "EN", "", None, True, 1, [], {}):
            with self.subTest(locale=locale), self.assertRaises(ValueError):
                fixture.generate(seed=42, count=2, locale=locale)
        for config in ({"seed": 42}, {"count": 2}):
            with self.assertRaises(TypeError):
                fixture.generate(**config)
        self.assertEqual(len(fixture.generate(seed=-42, count=1)), 1)

    def assert_seed_control(self, generate):
        created = []

        class Instrumented:
            def __init__(inner, locale, **kwargs):
                self.assertEqual(locale, Locale.EN)
                self.assertEqual(kwargs, {"seed": 42}, "explicit seed missing")
                created.append(inner)
                inner.calls = 0

            def words(inner, *, quantity):
                self.assertEqual(quantity, 3)
                inner.calls += 1
                return ["repeat"] * 3

        for _ in range(2):
            records = generate(seed=42, count=3, locale="en",
                               provider_factory=Instrumented)
            self.assertEqual([r["id"] for r in records],
                             ["doc-0001", "doc-0002", "doc-0003"])
            self.assertTrue(all(r["words"] == ["repeat"] * 3 for r in records))
        self.assertEqual(len(created), 2)
        self.assertIsNot(created[0], created[1])
        self.assertEqual([p.calls for p in created], [3, 3])

    def test_seed_control_and_collision_handling(self):
        self.assert_seed_control(fixture.generate)

    def test_omitted_seed_mutation_is_killed(self):
        tree = ast.parse(inspect.getsource(fixture.generate))
        changed = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id == "provider_factory":
                    node.keywords = [k for k in node.keywords if k.arg != "seed"]
                    changed += 1
        self.assertEqual(changed, 1)
        namespace = dict(vars(fixture))
        exec(compile(tree, "<omitted-seed-mutant>", "exec"), namespace)
        with self.assertRaisesRegex(AssertionError, "explicit seed missing"):
            self.assert_seed_control(namespace["generate"])

    def test_cli_json_and_configuration_errors(self):
        with patch("sys.argv", ["fixture.py", "--seed", "42", "--count", "2",
                                "--locale", "en"]), patch("sys.stdout", new_callable=io.StringIO) as output:
            fixture.main()
        self.assertEqual(json.loads(output.getvalue()), fixture.generate(seed=42, count=2))
        for args in ([], ["--seed", "true", "--count", "1", "--locale", "en"],
                     ["--seed", "42", "--count", "101", "--locale", "en"],
                     ["--seed", "42", "--count", "1", "--locale", "fr"]):
            with self.subTest(args=args), patch("sys.argv", ["fixture.py", *args]), patch("sys.stderr", new_callable=io.StringIO):
                with self.assertRaises(SystemExit) as error:
                    fixture.main()
                self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
