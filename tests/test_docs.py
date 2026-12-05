"""Run the code of the vignettes in docs/, so the documentation stays
correct. Blocks fenced as `py` read files fetched with environment-data
and are not run."""
import pathlib
import re

import pytest

DOCS = pathlib.Path(__file__).parents[1] / "docs"


@pytest.mark.parametrize("path", sorted(DOCS.glob("*.md")), ids=lambda p: p.name)
def test_vignette_runs(path):
    code = "\n".join(re.findall(r"```python\n(.*?)```", path.read_text(), re.S))
    exec(compile(code, str(path), "exec"), {})
