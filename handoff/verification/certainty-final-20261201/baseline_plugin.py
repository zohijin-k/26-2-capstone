"""Run final boundary tests against exact original main modules in memory.

No source checkout is swapped, no existing tree is changed, no policy double.
Loaded before pytest collects test imports. Only the two changed runtime modules
are restored from original main; all other runtime Python is unchanged.
"""
import importlib
import subprocess
from pathlib import Path


def pytest_configure(config):
    root = Path(__file__).resolve().parents[3]
    app = Path.cwd()
    for suffix in ('ocr/pdftext.py', 'rules/doc_check.py'):
        relative = str(app.relative_to(root) / 'demo/backend' / suffix)
        code = subprocess.check_output(['git', 'show', '17f73c1432a71aa59a09000bb3ce9951c14c6a2f:' + relative],
                                       cwd=root, text=True)
        name = 'demo.backend.' + suffix[:-3].replace('/', '.')
        module = importlib.import_module(name)
        exec(compile(code, relative, 'exec'), module.__dict__)
