"""GHSA-rr9w-vmjp-9cg9 is reached only through ImageMath. No Pillow release fixes it yet."""

import ast
from pathlib import Path


def test_nothing_here_uses_image_math():
    root = Path(__file__).resolve().parents[1]
    files = [p for d in ("kinetiq", "gnm", "tools", "examples") for p in (root / d).rglob("*.py")]
    assert len(files) > 100
    for path in files:
        for node in ast.walk(ast.parse(path.read_text("utf8"))):
            names = [a.name for a in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else [node.attr] if isinstance(node, ast.Attribute) else []
            assert not any("ImageMath" in n for n in names), path
