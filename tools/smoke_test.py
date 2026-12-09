"""Run every dashboard page headlessly and report exceptions. Usage: .venv/bin/python tools/smoke_test.py"""
import pathlib
import py_compile
import sys

from streamlit.testing.v1 import AppTest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
failed = 0
for page in sorted((ROOT / "app" / "views").glob("*.py")):
    if page.name.startswith("__"):
        continue
    try:                                              # AppTest swallows syntax errors, so compile first
        py_compile.compile(str(page), doraise=True)
    except py_compile.PyCompileError as error:
        failed += 1
        print(f"ERR {page.name}\n     {error.msg[:1500]}")
        continue
    app = AppTest.from_file(str(page), default_timeout=120)
    app.run()
    errors = [e.value for e in app.exception]
    if not errors and len(app.markdown) == 0:          # a page that renders nothing has failed silently
        errors = ["page rendered no content"]
    status = "OK " if not errors else "ERR"
    failed += bool(errors)
    print(f"{status} {page.name:18s} markdown={len(app.markdown):3d} charts/elements ok" if not errors else f"{status} {page.name}")
    for message in errors:
        print("    ", str(message)[:1500])
sys.exit(1 if failed else 0)
