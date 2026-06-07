"""Tests for llm-tool-arg-default-py."""

import pytest
from llm_tool_arg_default import ArgDefaults, from_schema


def test_fill_adds_missing_args():
    d = ArgDefaults()
    d.set("search", {"max_results": 5, "language": "en"})
    result = d.fill("search", {"query": "python"})
    assert result == {"query": "python", "max_results": 5, "language": "en"}


def test_fill_does_not_overwrite():
    d = ArgDefaults()
    d.set("search", {"max_results": 5})
    result = d.fill("search", {"query": "python", "max_results": 20})
    assert result["max_results"] == 20


def test_fill_all_defaults():
    d = ArgDefaults()
    d.set("search", {"max_results": 5, "language": "en"})
    result = d.fill("search", {})
    assert result == {"max_results": 5, "language": "en"}


def test_fill_no_registered_defaults_passthrough():
    d = ArgDefaults()
    result = d.fill("unknown_tool", {"x": 1})
    assert result == {"x": 1}


def test_fill_strict_raises_missing():
    d = ArgDefaults()
    with pytest.raises(KeyError) as exc_info:
        d.fill_strict("unknown_tool", {})
    assert "unknown_tool" in str(exc_info.value)


def test_fill_strict_passes():
    d = ArgDefaults()
    d.set("t", {"x": 1})
    result = d.fill_strict("t", {"y": 2})
    assert result == {"x": 1, "y": 2}


def test_get():
    d = ArgDefaults()
    d.set("t", {"x": 1, "y": 2})
    assert d.get("t") == {"x": 1, "y": 2}


def test_get_missing():
    d = ArgDefaults()
    assert d.get("missing") == {}


def test_has():
    d = ArgDefaults()
    assert not d.has("t")
    d.set("t", {})
    assert d.has("t")


def test_remove():
    d = ArgDefaults()
    d.set("t", {"x": 1})
    d.remove("t")
    assert not d.has("t")


def test_remove_missing_noop():
    d = ArgDefaults()
    d.remove("nonexistent")  # should not raise


def test_tool_names():
    d = ArgDefaults()
    d.set("a", {})
    d.set("b", {})
    assert set(d.tool_names()) == {"a", "b"}


def test_chaining():
    d = ArgDefaults()
    result = d.set("a", {"x": 1}).set("b", {"y": 2})
    assert result is d


def test_wrap_decorator():
    d = ArgDefaults()
    d.set("greet", {"greeting": "Hello", "punctuation": "!"})

    @d.wrap("greet")
    def greet(name, greeting="Hi", punctuation="."):
        return f"{greeting}, {name}{punctuation}"

    assert greet(name="Alice") == "Hello, Alice!"


def test_wrap_does_not_overwrite_provided():
    d = ArgDefaults()
    d.set("greet", {"greeting": "Hello"})

    @d.wrap("greet")
    def greet(name, greeting="Hi"):
        return f"{greeting}, {name}"

    assert greet(name="Alice", greeting="Hey") == "Hey, Alice"


def test_wrap_with_args():
    d = ArgDefaults()
    d.set("add", {"b": 10})

    @d.wrap_with_args("add")
    def add(a, b=0):
        return a + b

    assert add(5) == 15
    assert add(5, b=3) == 8


def test_from_schema_extracts_defaults():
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
    assert defaults == {"max_results": 5, "language": "en"}
    assert "query" not in defaults


def test_from_schema_no_defaults():
    schema = {
        "parameters": {
            "properties": {
                "query": {"type": "string"},
            }
        }
    }
    assert from_schema(schema) == {}


def test_from_schema_empty():
    assert from_schema({}) == {}


def test_from_schema_parameters_none():
    # Malformed schema must not crash; returns no defaults.
    assert from_schema({"parameters": None}) == {}


def test_from_schema_properties_not_dict():
    assert from_schema({"parameters": {"properties": []}}) == {}


def test_from_schema_top_level_properties():
    schema = {"properties": {"a": {"default": 1}, "b": {"type": "string"}}}
    assert from_schema(schema) == {"a": 1}


def test_set_does_not_alias_nested_caller_dict():
    d = ArgDefaults()
    src = {"opts": {"k": 1}}
    d.set("t", src)
    src["opts"]["k"] = 999
    assert d.get("t") == {"opts": {"k": 1}}


def test_get_returns_isolated_copy():
    d = ArgDefaults()
    d.set("t", {"opts": {"k": 1}})
    g = d.get("t")
    g["opts"]["k"] = 999
    assert d.get("t") == {"opts": {"k": 1}}


def test_fill_output_does_not_corrupt_registry():
    d = ArgDefaults()
    d.set("t", {"opts": {"k": 1}})
    out = d.fill("t", {})
    out["opts"]["k"] = 42
    assert d.get("t") == {"opts": {"k": 1}}
