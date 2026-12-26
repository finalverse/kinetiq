"""Generate the site editor from the installed SDK and v4 OpenXR Head."""
import json
from pathlib import Path

from kinetiq import ShapeConfig, load_shape
from kinetiq.studio import _study


def template():
    html = Path("kinetiq/atelier.html").read_text("utf8")
    return html.replace("/*RENDERER*/", '</script><script src="studio.js"></script>'
                        '<script src="expressions.js"></script><script>').replace(
                            "/*MESH*/", "KINETIQ_EXPRESSION_STUDY")


if __name__ == "__main__":
    data = _study(load_shape(ShapeConfig("openxr_head")))
    Path("docs/expressions.js").write_text(
        "// Evaluated GNM OpenXR Head v4 geometry. Google LLC, Apache-2.0.\n"
        + "const KINETIQ_EXPRESSION_STUDY=" + json.dumps(data, separators=(",", ":")) + ";\n", "utf8")
    Path("docs/atelier.html").write_text(template(), "utf8")
