"""Enforce the model seam: decision modules must not import the model client."""

import ast
import inspect
from types import ModuleType

FORBIDDEN = ("agentic_patterns.core.model", "agentic_patterns.core.anthropic_model", "anthropic", "langchain", "openai")


def model_imports(module: ModuleType) -> list[str]:
    tree = ast.parse(inspect.getsource(module))
    found = []
    for node in ast.walk(tree):
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        found += [n for n in names if n.startswith(FORBIDDEN)]
    return found
