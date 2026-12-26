"""Create a portable OpenXR editor in one new local file."""
import sys
import kinetiq

kinetiq.editor(sys.argv[1] if len(sys.argv) > 1 else "expression-study.html")
