"""Run the code of the vignettes in docs/, so the documentation stays
correct. Blocks marked `# needs internet` run only when NASA POWER is
reachable."""
import pathlib
import re

import pytest

from conftest import online

DOCS = pathlib.Path(__file__).parents[1] / "docs"


@pytest.mark.parametrize("path", sorted(DOCS.glob("*.md")), ids=lambda p: p.name)
def test_vignette_runs(path):
    blocks = re.findall(r"```python\n(.*?)```", path.read_text(), re.S)
    net = online()
    code = "\n".join(b for b in blocks if net or not b.startswith("# needs internet"))
    exec(compile(code, str(path), "exec"), {})
