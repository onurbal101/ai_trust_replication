import os
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from traitlets.config import Config


def execute_notebook(destination, output):
    notebook = nbformat.read("trust.ipynb", as_version=4)
    config = Config()
    if os.name == "posix":
        config.KernelManager.transport = "ipc"
    client = NotebookClient(
        notebook, config=config, timeout=600, kernel_name="python3", record_timing=False
    )
    environment = dict(
        os.environ,
        TRUST_RESULTS=str(output.resolve()),
        MPLBACKEND="module://matplotlib_inline.backend_inline",
    )
    client.create_kernel_manager()
    client.km.kernel_spec.argv[0] = sys.executable
    client.execute(cwd=str(Path.cwd()), env=environment)
    charts = []
    for cell in notebook.cells:
        cell.metadata.pop("execution", None)
        for result in cell.get("outputs", []):
            data = result.get("data", {})
            if "image/svg+xml" in data:
                charts.append(data)
    if len(charts) != 4 or not all(c.get("image/png") for c in charts):
        raise ValueError("Expected four SVG charts with PNG fallbacks.")
    nbformat.validate(notebook)
    nbformat.write(notebook, destination)
