"""GHSA-rr9w-vmjp-9cg9 is reached only through ImageMath. No Pillow release fixes it yet."""

import ast
from importlib.util import find_spec
from pathlib import Path


def test_nothing_here_uses_image_math():
    # The installed packages, so the check also holds for what is shipped.
    files = [p for name in ("kinetiq", "gnm") for d in find_spec(name).submodule_search_locations for p in Path(d).rglob("*.py")]
    assert any(p.name == "image_io.py" for p in files) and len(files) > 80
    for path in files:
        for node in ast.walk(ast.parse(path.read_text("utf8"))):
            names = [a.name for a in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else [node.attr] if isinstance(node, ast.Attribute) else []
            assert not any("ImageMath" in n for n in names), path
