"""Führt das Notebook und anschließend die lokale Wortanalyse aus."""
from pathlib import Path
import nbformat
from nbclient import NotebookClient

path = Path(__file__).with_name('Buchstabennetz.ipynb')
nb = nbformat.read(path, as_version=4)
for cell in nb.cells:
    if cell.cell_type == 'code':
        compile(cell.source, 'notebook', 'exec')
NotebookClient(nb, timeout=120, kernel_name='python3', resources={'metadata': {'path': str(path.parent)}}).execute()
nbformat.write(nb, path)
print('Standard-Notebook erfolgreich ausgeführt', flush=True)
nb.cells[3].source = nb.cells[3].source.replace("QUELLE = 'gutenberg'", "QUELLE = 'datei'").replace("MODUS = 'folge'", "MODUS = 'wort'")
NotebookClient(nb, timeout=120, kernel_name='python3', resources={'metadata': {'path': str(path.parent)}}).execute()
print('Lokaler Dateiimport und Wortmodus erfolgreich ausgeführt', flush=True)
