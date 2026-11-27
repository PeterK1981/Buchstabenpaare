"""Prüft nur die Ergänzung; vorhandene Bilder und Notebook-Ausgaben bleiben erhalten."""
from copy import deepcopy
from pathlib import Path
import nbformat
from nbclient import NotebookClient

root = Path(__file__).resolve().parent
path = root / 'Buchstabennetz.ipynb'
original = nbformat.read(path, as_version=4)
for variante in ('aktuell', 'wort'):
    cells = deepcopy(original.cells[:8])
    if variante == 'wort':
        cells[3].source += "\nMODUS = 'wort'"
    cells.append(nbformat.v4.new_code_cell("dateistamm = f'buchstabennetz_{quellpfad.stem}_{MODUS}'"))
    cells.append(deepcopy(original.cells[-1]))
    pruefung = nbformat.v4.new_notebook(cells=cells, metadata=deepcopy(original.metadata))
    NotebookClient(pruefung, timeout=120, kernel_name='python3',
                   resources={'metadata': {'path': str(root)}}).execute()
    if variante == 'aktuell':
        original.cells[-1] = pruefung.cells[-1]
        nbformat.write(original, path)
    print(f'Gruppierte Ansicht geprüft: {variante}', flush=True)
