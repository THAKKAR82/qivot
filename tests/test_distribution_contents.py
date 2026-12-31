"""Built archives hold exactly the allow-listed files and no IBM data (ADR 0009, section 1).

The sdist is built from the working tree, and the wheel from that sdist, as a user installing
from source would get it, with ``python -m build --no-isolation`` into a temporary directory.
Set ``QIVOT_DIST_DIR`` to a directory holding one built ``.tar.gz`` and one ``.whl`` to scan those
exact files instead (the release process, ADR 0009 section 8).

A member is reported when:

1. its path (after the sdist's ``qivot-<version>/`` prefix) starts with ``tests/``,
   ``experiments/``, ``docs/``, ``site/``, ``examples/`` or ``scripts/``;
2. it is not on the allow-list;
3. it is byte-identical (SHA-256) to a file under ``tests/fixtures/``;
4. its bytes match an IBM payload marker (whitespace-tolerant) or contain a SQLite header;
5. it contains the committed fixture's own ``last_update_date`` value;
6. it contains the IQM run fixtures' device label or one of their error-profile T1 values
   (release 0.3.0: no IQM device or fake-profile data in a package).
"""

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pytest

import qivot

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
IBM_FEZ = FIXTURES / "snapshots" / "synthetic_ibm_fez.json"
IQM_RUNS = sorted((FIXTURES / "iqm").glob("*.json"))
PROJECT_URLS = {
    "Homepage": "https://qivot.vercel.app/",
    "Repository": "https://github.com/THAKKAR82/qivot",
    "Changelog": "https://github.com/THAKKAR82/qivot/blob/main/CHANGELOG.md",
    "Issues": "https://github.com/THAKKAR82/qivot/issues",
}
VERSION = qivot.__version__
SDIST_PREFIX = f"qivot-{VERSION}/"
DIST_INFO = f"qivot-{VERSION}.dist-info/"

EXCLUDED_DIRECTORIES = ("tests/", "experiments/", "docs/", "site/", "examples/", "scripts/")
# hatchling always adds the VCS ignore file to an sdist; it holds no data (ADR 0009, section 1).
SDIST_FILES = {
    "pyproject.toml",
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
    "NOTICE",
    "AUTHORS",
    "PKG-INFO",
    ".gitignore",
}
WHEEL_FILES = {
    f"{DIST_INFO}{name}"
    for name in (
        "METADATA",
        "WHEEL",
        "RECORD",
        "entry_points.txt",
        "licenses/LICENSE",
        "licenses/NOTICE",
    )
}
PAYLOAD_MARKERS = (
    # Whitespace-tolerant, so indented payloads match too; the date may be tagged.
    re.compile(rb'"last_update_date"\s*:\s*(?:\{\s*"\$datetime"\s*:\s*)?"\d{4}-\d{2}-\d{2}'),
    re.compile(rb'\{\s*"\$datetime"\s*:\s*"\d{4}-'),
    re.compile(re.escape(b"SQLite format 3\x00")),
)


@dataclass(frozen=True)
class Archive:
    kind: str
    """``sdist`` or ``wheel``."""
    members: dict[str, bytes]
    """Member path (without the sdist prefix) -> bytes."""


def read_sdist(data: bytes) -> Archive:
    members: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for info in tar.getmembers():
            if not info.isfile():
                continue
            extracted = tar.extractfile(info)
            assert extracted is not None
            name = info.name.removeprefix(SDIST_PREFIX)
            members[name] = extracted.read()
    return Archive("sdist", members)


def read_wheel(data: bytes) -> Archive:
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        members = {
            info.filename: wheel.read(info) for info in wheel.infolist() if not info.is_dir()
        }
    return Archive("wheel", members)


def allowed(kind: str, name: str) -> bool:
    if kind == "sdist":
        return (
            name in SDIST_FILES or name == "src/qivot/py.typed" or _package_py(name, "src/qivot/")
        )
    return name in WHEEL_FILES or name == "qivot/py.typed" or _package_py(name, "qivot/")


def _package_py(name: str, root: str) -> bool:
    return name.startswith(root) and name.endswith(".py") and "__pycache__" not in name


@cache
def fixture_hashes() -> frozenset[str]:
    return frozenset(
        hashlib.sha256(p.read_bytes()).hexdigest() for p in FIXTURES.rglob("*") if p.is_file()
    )


@cache
def fixture_stamp() -> bytes:
    data = json.loads(IBM_FEZ.read_text(encoding="utf-8"))
    stamp = data["snapshot"]["provider_raw"]["properties"]["last_update_date"]
    value = stamp["$datetime"] if isinstance(stamp, dict) else stamp
    assert isinstance(value, str) and value
    return value.encode()


@cache
def iqm_markers() -> tuple[bytes, ...]:
    """The IQM run fixtures' device label and T1 values, as their JSON writes them."""
    markers: set[bytes] = set()
    for path in IQM_RUNS:
        raw = json.loads(path.read_text(encoding="utf-8"))["backend_snapshot"]["provider_raw"]
        markers.add(json.dumps(raw["static_quantum_architecture"]["dut_label"]).encode())
        markers.update(json.dumps(v).encode() for v in raw["error_profile"]["t1s"].values())
    assert len(markers) > 10
    return tuple(sorted(markers))


def findings(archive: Archive) -> list[str]:
    """Every member that meets any of the six conditions, one line per condition."""
    found: list[str] = []
    for name, data in sorted(archive.members.items()):
        where = f"{archive.kind}: {name}"
        if name.startswith(EXCLUDED_DIRECTORIES):
            found.append(f"{where}: in an excluded directory")
        if not allowed(archive.kind, name):
            found.append(f"{where}: not on the allow-list")
        if hashlib.sha256(data).hexdigest() in fixture_hashes():
            found.append(f"{where}: byte-identical to a file under tests/fixtures/")
        for marker in PAYLOAD_MARKERS:
            if marker.search(data):
                found.append(f"{where}: matches {marker.pattern!r}")
        if fixture_stamp() in data:
            found.append(f"{where}: contains the fixture's last_update_date")
        for value in iqm_markers():
            if value in data:
                found.append(f"{where}: contains IQM fixture value {value.decode()}")
    return found


def expected_members(kind: str) -> set[str]:
    """Exactly the allow-listed members: every package module, plus the fixed files."""
    modules = {str(p.relative_to(ROOT / "src")) for p in (ROOT / "src" / "qivot").rglob("*.py")} | {
        "qivot/py.typed"
    }
    if kind == "sdist":
        return {f"src/{m}" for m in modules} | SDIST_FILES
    return modules | WHEEL_FILES


# --- building ----------------------------------------------------------------------------------


def _git_status() -> str:
    return subprocess.run(
        ["git", "status", "--porcelain", "--ignored", "--untracked-files=all"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _in_virtual_environment(path: Path) -> bool:
    """True if a directory between ``ROOT`` and ``path`` holds ``pyvenv.cfg``."""
    return any((ROOT / parent / "pyvenv.cfg").is_file() for parent in path.parents)


def _is_environment_bytecode(entry: str) -> bool:
    """A bytecode cache file that Python writes inside a virtual environment.

    Running the build in an environment inside the repository for the first time makes Python
    write ``__pycache__`` files for the build tools there. They come from importing, not from
    the build, so the check leaves them out. Every other new file, a cache outside a virtual
    environment included, is still reported.
    """
    path = Path(entry[3:].strip('"'))
    return (
        "__pycache__" in path.parts
        and path.suffix in (".pyc", ".pyo")
        and _in_virtual_environment(path)
    )


def _tree_entries(status: str) -> set[str]:
    return {entry for entry in status.splitlines() if not _is_environment_bytecode(entry)}


def _build(*args: str) -> None:
    subprocess.run(
        [sys.executable, "-m", "build", "--no-isolation", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )


@dataclass(frozen=True)
class Built:
    sdist: Archive
    wheel: Archive
    status_before: str
    status_after: str


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Built]:
    given = os.environ.get("QIVOT_DIST_DIR")
    before = _git_status()
    if given:
        out = Path(given)
    else:
        out = tmp_path_factory.mktemp("dist")
        _build("--sdist", "--outdir", str(out), str(ROOT))
        (sdist_path,) = out.glob("*.tar.gz")
        _build("--wheel", "--outdir", str(out), str(sdist_path))
    (sdist_path,) = out.glob("*.tar.gz")
    (wheel_path,) = out.glob("*.whl")
    yield Built(
        read_sdist(sdist_path.read_bytes()),
        read_wheel(wheel_path.read_bytes()),
        before,
        _git_status(),
    )


def test_no_member_meets_any_condition(built: Built) -> None:
    assert findings(built.sdist) + findings(built.wheel) == []


@pytest.mark.parametrize("kind", ["sdist", "wheel"])
def test_archives_hold_exactly_the_allow_listed_members(built: Built, kind: str) -> None:
    archive = built.sdist if kind == "sdist" else built.wheel
    assert set(archive.members) == expected_members(kind)


def test_wheel_is_typed_and_licensed(built: Built) -> None:
    assert built.wheel.members["qivot/py.typed"] == b""
    assert built.wheel.members[f"{DIST_INFO}licenses/LICENSE"] == (ROOT / "LICENSE").read_bytes()
    assert built.wheel.members[f"{DIST_INFO}licenses/NOTICE"] == (ROOT / "NOTICE").read_bytes()
    metadata = built.wheel.members[f"{DIST_INFO}METADATA"].decode()
    assert "Name: qivot\n" in metadata
    assert f"Version: {VERSION}\n" in metadata
    assert "License-Expression: Apache-2.0\n" in metadata
    # Release 0.3.0 (user's step prompt, 2026-12-30): the project URLs, exactly these four.
    urls = [line for line in metadata.splitlines() if line.startswith("Project-URL: ")]
    assert urls == [f"Project-URL: {name}, {url}" for name, url in PROJECT_URLS.items()]


def test_build_writes_nothing_in_the_working_tree(built: Built) -> None:
    assert _tree_entries(built.status_after) == _tree_entries(built.status_before)


def test_working_tree_check_ignores_only_bytecode_inside_a_virtual_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys.modules[__name__], "ROOT", tmp_path)
    (tmp_path / ".venv-new").mkdir()
    (tmp_path / ".venv-new" / "pyvenv.cfg").write_text("home = /usr/bin\n")
    cache = "!! .venv-new/lib/python3.13/site-packages/build/__pycache__/__init__.cpython-313.pyc"
    kept = [
        "!! src/qivot/__pycache__/__init__.cpython-313.pyc",
        "!! .venv-new/lib/python3.13/site-packages/written_by_build.txt",
        "!! build/lib/qivot/__init__.py",
        "?? dist/qivot-0.4.0.dev0.tar.gz",
        "!! not-an-env/lib/__pycache__/x.cpython-313.pyc",
    ]
    assert _tree_entries("\n".join([cache, *kept]) + "\n") == set(kept)


# --- the scanner detects what it looks for -----------------------------------------------------


def _tar(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(SDIST_PREFIX + name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def _zip(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as wheel:
        for name, data in members.items():
            wheel.writestr(name, data)
    return buffer.getvalue()


def test_scanner_reports_the_fixture_under_tests_fixtures() -> None:
    name = "tests/fixtures/snapshots/synthetic_ibm_fez.json"
    archive = read_sdist(_tar({"README.md": b"# Qivot\n", name: IBM_FEZ.read_bytes()}))
    reported = findings(archive)
    for condition in (
        "in an excluded directory",
        "not on the allow-list",
        "byte-identical to a file under tests/fixtures/",
        "contains the fixture's last_update_date",
    ):
        assert f"sdist: {name}: {condition}" in reported
    assert not [line for line in reported if line.startswith("sdist: README.md")]


def test_scanner_reports_fixture_text_inside_a_python_file() -> None:
    text = IBM_FEZ.read_text(encoding="utf-8")
    source = f"PAYLOAD = {text!r}\n".encode()
    reported = findings(read_wheel(_zip({"qivot/leak.py": source, "qivot/clean.py": b"X = 1\n"})))
    # In a repr the fixture's newlines are escaped (a backslash and an n), which check 4's
    # whitespace-tolerant patterns do not cross; check 5 reports it.
    assert "wheel: qivot/leak.py: contains the fixture's last_update_date" in reported
    assert not [line for line in reported if line.startswith("wheel: qivot/clean.py")]


def test_payload_markers_match_the_committed_fixture() -> None:
    """Check 4 fires on the committed, indented fixture payload, not only on compact JSON."""
    data = IBM_FEZ.read_bytes()
    stamp, tagged, _ = PAYLOAD_MARKERS
    assert stamp.search(data) is not None
    assert len(tagged.findall(data)) > 100
    archive = read_sdist(_tar({"src/qivot/payload.py": data}))
    reported = findings(archive)
    assert [line for line in reported if line.startswith("sdist: src/qivot/payload.py: matches")]


def test_scanner_reports_a_store_and_a_tagged_date() -> None:
    members = {
        "qivot/store.py": b"SQLite format 3\x00...",
        "qivot/tagged.py": b'D = {"$datetime": "2025-01-01T00:00:00+00:00"}\n',
        "qivot/stamp.py": b'P = {"last_update_date": "2025-01-01T00:00:00Z"}\n',
    }
    reported = findings(Archive("wheel", members))
    for name in members:
        assert [line for line in reported if line.startswith(f"wheel: {name}: matches")], name


def test_scanner_reports_iqm_fixture_values() -> None:
    """Check 6: an IQM error profile copied into a module, compact or indented."""
    raw = json.loads(IQM_RUNS[0].read_text(encoding="utf-8"))["backend_snapshot"]["provider_raw"]
    members = {
        "qivot/profile.py": f"PROFILE = {json.dumps(raw['error_profile']['t1s'])}\n".encode(),
        "qivot/label.py": json.dumps(raw["static_quantum_architecture"], indent=2).encode(),
        "qivot/clean.py": b"X = 1\n",
    }
    reported = findings(Archive("wheel", members))
    assert [line for line in reported if line.startswith("wheel: qivot/profile.py: contains IQM")]
    assert [line for line in reported if line.startswith("wheel: qivot/label.py: contains IQM")]
    assert not [line for line in reported if line.startswith("wheel: qivot/clean.py")]
