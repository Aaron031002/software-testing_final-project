"""Find tests coupled to implementation details rather than behaviour.

A test is coupled when its source, directly or through a helper of its file,
    - takes the monkeypatch fixture or uses unittest.mock,
    - uses the inspect module, or
    - builds a str or bytes subclass (a spy for the codec name passed inside).

Such a test can kill a mutant that no caller could notice, e.g. 'utf-8' ->
'UTF-8'. The rule is deliberately broad and applied to every arm alike; a few
legitimate uses, such as freezing the clock, are excluded with the rest.
"""

from __future__ import annotations

import ast

MARKERS = {"monkeypatch", "inspect", "mock", "MagicMock", "patch"}


def _marked(node: ast.AST) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.arg) and n.arg == "monkeypatch":
            return True
        if isinstance(n, ast.Name) and n.id in MARKERS:
            return True
        if isinstance(n, ast.ClassDef) and any(
                isinstance(b, ast.Name) and b.id in ("str", "bytes") for b in n.bases):
            return True
    return False


def coupled_tests(source: str) -> set[str]:
    """Names ('test_x' or 'TestK::test_x') of the coupled tests in one file."""
    tree = ast.parse(source)
    defs = {n.name: n for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    uses = {name: {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
            | {x.arg for x in ast.walk(n) if isinstance(x, ast.arg)}
            for name, n in defs.items()}
    # Test classes are judged method by method, so they do not taint each other.
    tainted = {name for name, n in defs.items()
               if _marked(n) and not name.startswith("Test")}
    while True:
        more = {name for name in defs if name not in tainted
                and not name.startswith("Test") and uses[name] & tainted}
        if not more:
            break
        tainted |= more
    found = {name for name in tainted if name.startswith("test")}
    for name, node in defs.items():
        if isinstance(node, ast.ClassDef) and name.startswith("Test"):
            for m in node.body:
                if isinstance(m, ast.FunctionDef) and m.name.startswith("test"):
                    names = {x.id for x in ast.walk(m) if isinstance(x, ast.Name)} | {
                        x.arg for x in ast.walk(m) if isinstance(x, ast.arg)}
                    if _marked(m) or names & tainted:
                        found.add(f"{name}::{m.name}")
    return found
