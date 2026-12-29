"""Check that runs stored in one environment read the same in the other (ADR 0014, section a).

The ``ibm`` and ``iqm`` extras cannot share an environment, so this drives both environments'
``qivot`` commands against one temporary store (``QIVOT_HOME``):

1. the IQM environment records two runs of ``examples/bell.py`` on ``iqm_fake_garnet``;
2. the IBM environment records two runs on ``fake_fez``;
3. each environment then runs ``qivot runs``, ``qivot show`` (text and ``--json``) on all four
   runs, and ``qivot compare`` (text and ``--json``) on the IQM pair, the IBM pair and one
   IQM-IBM pair.

Every output of step 3 must be byte-identical between the two environments, except the numpy
version a comparison's sampling floor records in ``rng`` (each environment records its own),
and the store's bytes must not change during step 3. Offline: no network, no account. Run
from the checkout:

    .venv/bin/python scripts/check_cross_environment.py \\
        --ibm .venv/bin/qivot --iqm .venv-iqm/bin/qivot
"""

import argparse
import difflib
import hashlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BELL = ROOT / "examples" / "bell.py"
CREDENTIAL_VARIABLES = ("IQM_TOKEN", "IQM_TOKENS_FILE", "IQM_SERVER_URL", "QISKIT_IBM_TOKEN")


def qivot(command: Path, store: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if k not in CREDENTIAL_VARIABLES}
    env["QIVOT_HOME"] = str(store)
    out = subprocess.run(
        [str(command), *args], capture_output=True, text=True, env=env, check=False
    )
    if out.returncode != 0:
        raise SystemExit(f"{command} {' '.join(args)} exited {out.returncode}:\n{out.stderr}")
    return out.stdout


def record(command: Path, store: Path, backend: str) -> str:
    return qivot(command, store, "run", str(BELL), "--backend", backend, "--seed", "7").strip()


RNG_VERSION = re.compile(r'("rng": "[^"]*; numpy )[^"]+"')


def _without_rng_version(output: str) -> str:
    """A comparison records the numpy version that drew its sampling floor (``rng``); each
    environment records its own. Every number must still be equal."""
    return RNG_VERSION.sub(r'\1<version>"', output)


def digest(store: Path) -> str:
    return hashlib.sha256((store / "qci.db").read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--ibm", type=Path, required=True, help="the IBM environment's qivot")
    parser.add_argument("--iqm", type=Path, required=True, help="the IQM environment's qivot")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        store = Path(tmp) / "store"
        iqm_runs = [record(args.iqm, store, "iqm_fake_garnet") for _ in range(2)]
        ibm_runs = [record(args.ibm, store, "fake_fez") for _ in range(2)]
        reads: list[list[str]] = [["runs"]]
        for run_id in (*iqm_runs, *ibm_runs):
            reads += [["show", run_id], ["show", run_id, "--json"]]
        for baseline, candidate in (iqm_runs, ibm_runs, (iqm_runs[0], ibm_runs[0])):
            for extra in ([], ["--json"], ["--verbose"]):
                reads.append(["compare", baseline, candidate, "--observable", "bell=00,11", *extra])
        before = digest(store)
        differ: list[list[str]] = []
        numpy_only: list[list[str]] = []
        for read in reads:
            ibm_out, iqm_out = qivot(args.ibm, store, *read), qivot(args.iqm, store, *read)
            if ibm_out == iqm_out:
                status = "same"
            elif _without_rng_version(ibm_out) == _without_rng_version(iqm_out):
                status = "same, except the recorded numpy version"
                numpy_only.append(read)
            else:
                status = "DIFFERS"
            print(f"{status:8} qivot {' '.join(read)}")
            if status == "DIFFERS":
                differ.append(read)
                diff = difflib.unified_diff(
                    ibm_out.splitlines(), iqm_out.splitlines(), "ibm", "iqm", lineterm="", n=1
                )
                print("\n".join(f"         {line}" for line in list(diff)[:40]))
        unchanged = digest(store) == before
        print(f"IQM runs: {', '.join(iqm_runs)}; IBM runs: {', '.join(ibm_runs)}")
        print(
            f"{len(reads) - len(differ)} of {len(reads)} reads identical in both environments, "
            f"{len(numpy_only)} of them except the numpy version a comparison records"
        )
        print(f"store bytes unchanged by the reads: {unchanged}")
        return 0 if not differ and unchanged else 1


if __name__ == "__main__":
    sys.exit(main())
