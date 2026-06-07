"""llm-tool-arg-default-py — fill missing LLM tool arguments from registered defaults."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ArgDefaults:
    """
    Per-tool default argument registry.

    When an LLM omits optional tool arguments, fill them in from registered
    defaults before executing the tool.

    Example::

        defaults = ArgDefaults()
        defaults.set("search", {"max_results": 5, "language": "en"})
        defaults.set("fetch", {"timeout": 10, "follow_redirects": True})

        # Fill missing args
        args = defaults.fill("search", {"query": "python"})
        # {"query": "python", "max_results": 5, "language": "en"}

        # Already-provided args are NOT overwritten
        args = defaults.fill("search", {"query": "python", "max_results": 20})
        # {"query": "python", "max_results": 20, "language": "en"}

        # Wrap a tool function
        @defaults.wrap("search")
        def search(query, max_results=10, language="en"):
            ...
    """

    _defaults: dict = field(default_factory=dict, init=False, repr=False)

    def set(self, tool_name: str, defaults: dict[str, Any]) -> "ArgDefaults":
        """Register default arguments for a tool.

        Defaults are deep-copied so later mutations of the caller's dict do
        not leak into the registry.
        """
        self._defaults[tool_name] = copy.deepcopy(dict(defaults))
        return self

    def get(self, tool_name: str) -> dict[str, Any]:
        """Return a copy of the registered defaults for a tool (empty dict if none)."""
        return copy.deepcopy(self._defaults.get(tool_name, {}))

    def fill(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        """
        Return a new dict with missing args filled from defaults.

        Args that are already provided in *args* are NOT overwritten. Values
        pulled from the registry are deep-copied so mutating the returned dict
        cannot corrupt the stored defaults.
        """
        merged = copy.deepcopy(self._defaults.get(tool_name, {}))
        merged.update(args)
        return merged

    def fill_strict(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        """
        Like fill(), but raise KeyError if the tool has no registered defaults.
        """
        if tool_name not in self._defaults:
            raise KeyError(f"No defaults registered for tool '{tool_name}'.")
        return self.fill(tool_name, args)

    def remove(self, tool_name: str) -> "ArgDefaults":
        """Remove defaults for a tool."""
        self._defaults.pop(tool_name, None)
        return self

    def has(self, tool_name: str) -> bool:
        """Return True if defaults are registered for *tool_name*."""
        return tool_name in self._defaults

    def tool_names(self) -> list[str]:
        """Return all tool names with registered defaults."""
        return list(self._defaults.keys())

    def wrap(self, tool_name: str):
        """
        Decorator that fills missing kwargs from defaults before each call.

        The decorated function must accept keyword arguments only.
        """
        import functools

        def decorator(fn):
            @functools.wraps(fn)
            def wrapper(**kwargs):
                filled = self.fill(tool_name, kwargs)
                return fn(**filled)

            return wrapper

        return decorator

    def wrap_with_args(self, tool_name: str):
        """
        Decorator that fills missing kwargs from defaults; supports positional args.
        """
        import functools

        def decorator(fn):
            @functools.wraps(fn)
            def wrapper(*args, **kwargs):
                filled_kwargs = self.fill(tool_name, kwargs)
                return fn(*args, **filled_kwargs)

            return wrapper

        return decorator


def from_schema(schema: dict) -> dict[str, Any]:
    """
    Extract default values from a JSON Schema tool definition.

    Looks for ``"default"`` keys under each property in the schema.

    Args:
        schema: A JSON Schema dict (e.g. from an OpenAI tool definition).

    Returns:
        Dict of {param_name: default_value} for params that have defaults.
    """
    defaults: dict[str, Any] = {}
    params = schema.get("parameters", schema)
    if not isinstance(params, dict):
        return defaults
    props = params.get("properties", {})
    if not isinstance(props, dict):
        return defaults
    for name, prop in props.items():
        if isinstance(prop, dict) and "default" in prop:
            defaults[name] = prop["default"]
    return defaults


__all__ = ["ArgDefaults", "from_schema"]
