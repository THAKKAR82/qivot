"""The README's IQM quickstart runs as written in the IQM environment (release 0.3.0).

As in tests/test_readme.py: the install lines are not run, ``qivot`` on PATH runs this
checkout's CLI with this environment's interpreter, ``HOME`` is new and empty and
``QIVOT_HOME`` is unset, so the store is the per-user default inside that HOME.
"""

import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.iqm

ROOT = Path(__file__).resolve().parents[2]
INSTALL_LINE = re.compile(r"^(python3? -m venv |source |python -m pip install )")


def _readme() -> str:
    return (ROOT / "README.md").read_text(encoding="utf-8")


def _between(text: str, heading: str) -> str:
    start = text.index(f"\n{heading}\n")
    ends = [i for i in (text.find("\n## ", start + 1), text.find("\n### ", start + 1)) if i != -1]
    return text[start : min(ends) if ends else len(text)]


def _bash_blocks(text: str) -> list[str]:
    return re.findall(r"```bash\n(.*?)```", text, flags=re.DOTALL)


def iqm_quickstart() -> str:
    (block,) = _bash_blocks(_between(_readme(), "### IQM quickstart (simulated devices only)"))
    return "\n".join(line for line in block.splitlines() if not INSTALL_LINE.match(line)) + "\n"


def bell_block() -> str:
    quickstart = _between(_readme(), "## Quickstart (about five minutes)")
    (block,) = [b for b in _bash_blocks(quickstart) if b.startswith("cat > bell.py")]
    return block


def test_the_iqm_quickstart_is_what_the_test_runs() -> None:
    assert [line for line in iqm_quickstart().splitlines() if line.startswith("qivot ")] == [
        "qivot doctor",
        "qivot run bell.py --backend iqm_fake_garnet --seed 7",
        "qivot run bell.py --backend iqm_fake_garnet --seed 7",
        "qivot runs",
        "qivot compare 'iqm_fake_garnet:latest~1' iqm_fake_garnet:latest",
    ]


@pytest.mark.skipif(
    os.name != "posix" or shutil.which("bash") is None, reason="the quickstart is a bash script"
)
def test_the_iqm_quickstart_runs_as_written(tmp_path: Path) -> None:
    home, work, bin_dir = tmp_path / "home", tmp_path / "work", tmp_path / "bin"
    for directory in (home, work, bin_dir):
        directory.mkdir()
    code = "import sys; from qivot.cli.app import main; sys.argv[0] = 'qivot'; main()"
    shim = bin_dir / "qivot"
    shim.write_text(
        "#!/bin/sh\n"
        f"PYTHONPATH={shlex.quote(str(ROOT / 'src'))} exec {shlex.quote(sys.executable)} "
        f'-c {shlex.quote(code)} "$@"\n',
        encoding="utf-8",
    )
    shim.chmod(0o755)
    env = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
        "HOME": str(home),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
    }
    script = "set -euo pipefail\n" + bell_block() + iqm_quickstart()
    result = subprocess.run(
        ["bash", "-c", script], cwd=work, env=env, capture_output=True, text=True, timeout=600
    )
    assert result.returncode == 0, result.stdout + result.stderr
    out, err = result.stdout, result.stderr
    assert "ok       iqm extra: iqm-client 37.1.1" in out
    assert "the fake ignores a simulator seed" in err
    assert out.count("iqm_fake_garnet") >= 2
    assert "physical footprint: unchanged" in out
    assert "simulator model inputs" in out
    stores = list(home.rglob("qci.db"))
    assert len(stores) == 1 and stores[0].is_relative_to(home)
