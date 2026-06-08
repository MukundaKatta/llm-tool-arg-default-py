"""Tests for llm-tool-arg-default-py.

These tests use only the standard-library ``unittest`` framework and have no
third-party dependencies. Run them with::

    python3 -m unittest discover -s tests
"""

import unittest

from llm_tool_arg_default import ArgDefaults, from_schema


class FillTests(unittest.TestCase):
    def test_fill_adds_missing_args(self):
        d = ArgDefaults()
        d.set("search", {"max_results": 5, "language": "en"})
        result = d.fill("search", {"query": "python"})
        self.assertEqual(
            result, {"query": "python", "max_results": 5, "language": "en"}
        )

    def test_fill_does_not_overwrite(self):
        d = ArgDefaults()
        d.set("search", {"max_results": 5})
        result = d.fill("search", {"query": "python", "max_results": 20})
        self.assertEqual(result["max_results"], 20)

    def test_fill_all_defaults(self):
        d = ArgDefaults()
        d.set("search", {"max_results": 5, "language": "en"})
        result = d.fill("search", {})
        self.assertEqual(result, {"max_results": 5, "language": "en"})

    def test_fill_no_registered_defaults_passthrough(self):
        d = ArgDefaults()
        result = d.fill("unknown_tool", {"x": 1})
        self.assertEqual(result, {"x": 1})

    def test_fill_returns_new_dict(self):
        d = ArgDefaults()
        d.set("t", {"a": 1})
        args = {"b": 2}
        result = d.fill("t", args)
        self.assertIsNot(result, args)
        # The caller's input dict must not be mutated.
        self.assertEqual(args, {"b": 2})

    def test_fill_falsy_provided_value_not_replaced(self):
        # A provided falsy value (0, "", None, False) must win over the default.
        d = ArgDefaults()
        d.set("t", {"count": 5, "flag": True})
        result = d.fill("t", {"count": 0, "flag": False})
        self.assertEqual(result["count"], 0)
        self.assertIs(result["flag"], False)


class FillStrictTests(unittest.TestCase):
    def test_fill_strict_raises_missing(self):
        d = ArgDefaults()
        with self.assertRaises(KeyError) as ctx:
            d.fill_strict("unknown_tool", {})
        self.assertIn("unknown_tool", str(ctx.exception))

    def test_fill_strict_passes(self):
        d = ArgDefaults()
        d.set("t", {"x": 1})
        result = d.fill_strict("t", {"y": 2})
        self.assertEqual(result, {"x": 1, "y": 2})


class RegistryTests(unittest.TestCase):
    def test_get(self):
        d = ArgDefaults()
        d.set("t", {"x": 1, "y": 2})
        self.assertEqual(d.get("t"), {"x": 1, "y": 2})

    def test_get_missing(self):
        d = ArgDefaults()
        self.assertEqual(d.get("missing"), {})

    def test_has(self):
        d = ArgDefaults()
        self.assertFalse(d.has("t"))
        d.set("t", {})
        self.assertTrue(d.has("t"))

    def test_remove(self):
        d = ArgDefaults()
        d.set("t", {"x": 1})
        d.remove("t")
        self.assertFalse(d.has("t"))

    def test_remove_missing_noop(self):
        d = ArgDefaults()
        d.remove("nonexistent")  # should not raise

    def test_tool_names(self):
        d = ArgDefaults()
        d.set("a", {})
        d.set("b", {})
        self.assertEqual(set(d.tool_names()), {"a", "b"})

    def test_chaining(self):
        d = ArgDefaults()
        result = d.set("a", {"x": 1}).set("b", {"y": 2})
        self.assertIs(result, d)
        self.assertIs(d.remove("a"), d)

    def test_set_accepts_iterable_of_pairs(self):
        # set() calls dict(defaults), so an iterable of pairs is accepted too.
        d = ArgDefaults()
        d.set("t", [("x", 1), ("y", 2)])
        self.assertEqual(d.get("t"), {"x": 1, "y": 2})


class WrapTests(unittest.TestCase):
    def test_wrap_decorator(self):
        d = ArgDefaults()
        d.set("greet", {"greeting": "Hello", "punctuation": "!"})

        @d.wrap("greet")
        def greet(name, greeting="Hi", punctuation="."):
            return f"{greeting}, {name}{punctuation}"

        self.assertEqual(greet(name="Alice"), "Hello, Alice!")

    def test_wrap_does_not_overwrite_provided(self):
        d = ArgDefaults()
        d.set("greet", {"greeting": "Hello"})

        @d.wrap("greet")
        def greet(name, greeting="Hi"):
            return f"{greeting}, {name}"

        self.assertEqual(greet(name="Alice", greeting="Hey"), "Hey, Alice")

    def test_wrap_preserves_metadata(self):
        d = ArgDefaults()
        d.set("greet", {})

        @d.wrap("greet")
        def greet(name):
            """Greet someone."""
            return name

        self.assertEqual(greet.__name__, "greet")
        self.assertEqual(greet.__doc__, "Greet someone.")

    def test_wrap_with_args(self):
        d = ArgDefaults()
        d.set("add", {"b": 10})

        @d.wrap_with_args("add")
        def add(a, b=0):
            return a + b

        self.assertEqual(add(5), 15)
        self.assertEqual(add(5, b=3), 8)


class FromSchemaTests(unittest.TestCase):
    def test_from_schema_extracts_defaults(self):
        schema = {
            "parameters": {
                "properties": {
                    "query": {"type": "string"},
                    "max_results": {"type": "integer", "default": 5},
                    "language": {"type": "string", "default": "en"},
                }
            }
        }
        defaults = from_schema(schema)
        self.assertEqual(defaults, {"max_results": 5, "language": "en"})
        self.assertNotIn("query", defaults)

    def test_from_schema_no_defaults(self):
        schema = {"parameters": {"properties": {"query": {"type": "string"}}}}
        self.assertEqual(from_schema(schema), {})

    def test_from_schema_empty(self):
        self.assertEqual(from_schema({}), {})

    def test_from_schema_parameters_none(self):
        # Malformed schema must not crash; returns no defaults.
        self.assertEqual(from_schema({"parameters": None}), {})

    def test_from_schema_properties_not_dict(self):
        self.assertEqual(from_schema({"parameters": {"properties": []}}), {})

    def test_from_schema_top_level_properties(self):
        schema = {"properties": {"a": {"default": 1}, "b": {"type": "string"}}}
        self.assertEqual(from_schema(schema), {"a": 1})

    def test_from_schema_default_none_is_kept(self):
        # An explicit "default": null in the schema is a real default value.
        schema = {"properties": {"a": {"default": None}}}
        self.assertEqual(from_schema(schema), {"a": None})

    def test_from_schema_roundtrip_into_registry(self):
        schema = {
            "parameters": {
                "properties": {
                    "max_results": {"type": "integer", "default": 5},
                }
            }
        }
        d = ArgDefaults()
        d.set("search", from_schema(schema))
        self.assertEqual(d.fill("search", {"q": "x"}), {"q": "x", "max_results": 5})


class IsolationTests(unittest.TestCase):
    def test_set_does_not_alias_nested_caller_dict(self):
        d = ArgDefaults()
        src = {"opts": {"k": 1}}
        d.set("t", src)
        src["opts"]["k"] = 999
        self.assertEqual(d.get("t"), {"opts": {"k": 1}})

    def test_get_returns_isolated_copy(self):
        d = ArgDefaults()
        d.set("t", {"opts": {"k": 1}})
        g = d.get("t")
        g["opts"]["k"] = 999
        self.assertEqual(d.get("t"), {"opts": {"k": 1}})

    def test_fill_output_does_not_corrupt_registry(self):
        d = ArgDefaults()
        d.set("t", {"opts": {"k": 1}})
        out = d.fill("t", {})
        out["opts"]["k"] = 42
        self.assertEqual(d.get("t"), {"opts": {"k": 1}})


if __name__ == "__main__":
    unittest.main()
