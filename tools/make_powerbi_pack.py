"""Write the Power BI starter pack to powerbi/ (data/*.csv, sasria_theme.json, measures.dax; STEPS.md lives there already).

Run after every new notebook export:  .venv/bin/python tools/make_powerbi_pack.py
"""
import io
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from lib import powerbi  # noqa: E402

with zipfile.ZipFile(io.BytesIO(powerbi.pack())) as archive:
    for name in archive.namelist():
        if name == "STEPS.md":
            continue
        target = ROOT / "powerbi" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(archive.read(name))
        print("wrote", target.relative_to(ROOT))
