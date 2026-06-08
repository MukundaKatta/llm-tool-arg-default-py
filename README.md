# llm-tool-arg-default-py

[![CI](https://github.com/MukundaKatta/llm-tool-arg-default-py/actions/workflows/ci.yml/badge.svg)](https://github.com/MukundaKatta/llm-tool-arg-default-py/actions/workflows/ci.yml)

Fill missing LLM tool arguments from registered defaults. When a model omits optional parameters, inject them before execution.

Language models frequently leave out optional tool parameters, leaving your
tool code to guess sensible values. This tiny, dependency-free library lets you
register per-tool defaults once and merge them into whatever arguments the model
actually produced — without ever overwriting values the model did supply.

## Install

```bash
pip install llm-tool-arg-default-py
```

## Usage

```python
from llm_tool_arg_default import ArgDefaults, from_schema

defaults = ArgDefaults()
defaults.set("search", {"max_results": 5, "language": "en"})
defaults.set("fetch",  {"timeout": 10, "follow_redirects": True})

# Fill missing args (provided args are NOT overwritten)
args = defaults.fill("search", {"query": "python"})
# {"query": "python", "max_results": 5, "language": "en"}

args = defaults.fill("search", {"query": "python", "max_results": 20})
# {"query": "python", "max_results": 20, "language": "en"}

# Decorator
@defaults.wrap("search")
def search(query, max_results=10, language="en"):
    ...

# Extract defaults from a JSON Schema tool definition
schema_defaults = from_schema(tool_schema)
```

### Bootstrapping defaults from a tool schema

If you already describe your tools with JSON Schema (for example, the
`parameters` block of an OpenAI/Anthropic function/tool definition), you can pull
the declared defaults straight out of the schema and register them:

```python
from llm_tool_arg_default import ArgDefaults, from_schema

search_tool = {
    "name": "search",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "max_results": {"type": "integer", "default": 5},
            "language": {"type": "string", "default": "en"},
        },
        "required": ["query"],
    },
}

defaults = ArgDefaults()
defaults.set("search", from_schema(search_tool))

# A model call that only supplied `query`:
defaults.fill("search", {"query": "python"})
# {"query": "python", "max_results": 5, "language": "en"}
```

## API

### `ArgDefaults`

A per-tool registry of default arguments. All accessors return copies, so the
stored defaults can never be mutated by a caller through a returned dict.

| Method | Description |
| --- | --- |
| `set(tool_name, defaults)` | Register (deep-copied) defaults for a tool. Returns `self` for chaining. |
| `get(tool_name)` | Return a copy of the defaults for a tool (empty dict if none). |
| `fill(tool_name, args)` | Return a new dict with missing args filled from defaults. Args already present in `args` win and are never overwritten; the input dict is not mutated. |
| `fill_strict(tool_name, args)` | Like `fill`, but raises `KeyError` if the tool has no registered defaults. |
| `remove(tool_name)` | Remove a tool's defaults (no-op if absent). Returns `self`. |
| `has(tool_name)` | `True` if defaults are registered for the tool. |
| `tool_names()` | List of all registered tool names. |
| `wrap(tool_name)` | Decorator that fills missing **keyword** args before each call. |
| `wrap_with_args(tool_name)` | Decorator like `wrap` that also passes through positional args. |

### `from_schema(schema)`

Extract `{param_name: default_value}` from a JSON Schema tool definition. It
reads the `default` key of each entry under `properties`, looking inside a
`parameters` block first and falling back to the top level. Malformed schemas
(e.g. `parameters` is `None`, or `properties` is not a dict) return `{}` instead
of raising.

## Development

The test suite uses only the Python standard library (`unittest`) — no
third-party dependencies are required.

```bash
python -m unittest discover -s tests -v
```

## License

MIT
