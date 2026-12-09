"""Run the team notebook locally (unchanged code) against the local data copy.

Usage: .venv/bin/python tools/run_notebook.py notebook/Challenge2_final_v7.ipynb [--append notebook/cells/X.py ...]

--append adds extra cells (e.g. MODEL 8 and the EXPORT cell) to the end of the RUN COPY only.
After the run, build/content/artifacts is copied to artifacts/ for the dashboard.

The only change made to the copy that runs: every "/content" path is pointed at build/content,
which links to data/raw. The original notebook file is never modified.
"""
import sys, time, shutil, pathlib, nbformat
from nbclient import NotebookClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
args = sys.argv[1:]
src = pathlib.Path(args[0])
append = [pathlib.Path(a) for a in args[args.index("--append") + 1:]] if "--append" in args else []
content = ROOT / "build" / "content"
content.mkdir(parents=True, exist_ok=True)
for leftover in content.iterdir():                        # start clean: figures and exports from an older notebook must not survive
    if leftover.name not in ("data", "sasria_sdc"):
        shutil.rmtree(leftover) if leftover.is_dir() and not leftover.is_symlink() else leftover.unlink()
for name, target in {"data": ROOT / "data/raw/csv", "sasria_sdc": ROOT / "data/raw/sasria_sdc"}.items():
    link = content / name
    if not link.exists():
        link.symlink_to(target)

nb = nbformat.read(src, as_version=4)
for cell in nb.cells:
    if cell.cell_type == "code":
        cell.source = cell.source.replace("/content", str(content))
        cell.outputs, cell.execution_count = [], None

for extra in append:
    nb.cells.append(nbformat.v4.new_code_cell(extra.read_text()))

start = time.time()
client = NotebookClient(nb, timeout=3600, kernel_name="dirisa", allow_errors=True,
                        resources={"metadata": {"path": str(content)}})
client.on_cell_executed = lambda cell, cell_index, execute_reply: print(
    f"[{time.time() - start:7.1f}s] cell {cell_index:3d} {cell.source.splitlines()[0][:80] if cell.source else ''}"
    + ("   <-- ERROR" if any(o.get('output_type') == 'error' for o in cell.outputs) else ""), flush=True)
client.execute()
out = ROOT / "build" / (src.stem + "_executed.ipynb")
nbformat.write(nb, out)
exported = content / "artifacts"
if exported.exists():
    shutil.rmtree(ROOT / "artifacts", ignore_errors=True)
    shutil.copytree(exported, ROOT / "artifacts")
    print("artifacts copied to", ROOT / "artifacts")
print("saved", out, f"total {time.time() - start:.0f}s")
