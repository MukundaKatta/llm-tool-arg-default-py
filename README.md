# llm-tool-arg-default-py

Fill missing LLM tool arguments from registered defaults. When a model omits optional parameters, inject them before execution.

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

## License

MIT
