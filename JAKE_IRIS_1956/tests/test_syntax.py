import compileall
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_python_syntax():
    assert compileall.compile_dir(ROOT, quiet=1, force=True)
