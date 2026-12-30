"""Boundary rules from docs/architecture.md, ADR 0002 and ADR 0014 (section l)."""

import ast
import functools
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "qivot"
TESTS = ROOT / "tests"
PROVIDER_SDKS = ("qiskit", "qiskit_ibm_runtime", "qiskit_aer", "iqm")
IBM_SDKS = ("qiskit", "qiskit_ibm_runtime", "qiskit_aer")
IBM_ONLY_SDKS = ("qiskit_ibm_runtime",)
"""qiskit and qiskit_aer are in both environments (ADR 0014, section a); only the IBM runtime
needs the ibm extra."""
IQM_PACKAGE = SRC / "adapters" / "qiskit_iqm"
IQM_SDK_PACKAGE = IQM_PACKAGE / "sdk"
IQM_SDK_MODULE = "qivot.adapters.qiskit_iqm.sdk"
IQM_BOUNDARY = IQM_PACKAGE / "boundary.py"
SDK_CONDITION = re.compile(r"qiskit|iqm|find_spec|importlib|QIVOT_TEST_PROVIDER", re.IGNORECASE)


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
    return found


def _violations(paths: list[Path]) -> list[str]:
    bad = []
    for path in paths:
        for module in _imported_modules(path):
            if module.split(".")[0] in PROVIDER_SDKS:
                bad.append(f"{path.relative_to(SRC)} imports {module}")
    return bad


def test_domain_and_core_never_import_provider_sdks() -> None:
    paths = sorted((SRC / "domain").rglob("*.py")) + sorted((SRC / "core").rglob("*.py"))
    assert paths, "expected domain/core sources"
    assert _violations(paths) == []


def test_only_adapters_import_provider_sdks() -> None:
    paths = [p for p in SRC.rglob("*.py") if "adapters" not in p.relative_to(SRC).parts]
    assert _violations(paths) == []


def test_importing_neutral_layers_does_not_load_qiskit() -> None:
    code = (
        "import sys; import qivot.domain.run, qivot.domain.comparison, qivot.core.ports, "
        "qivot.services.run_service, qivot.services.compare_service, qivot.compare.footprint, "
        "qivot.compare.hardware, qivot.compare.distribution, qivot.compare.divergence, "
        "qivot.compare.sampling, "
        "qivot.compare.sections, "
        "qivot.adapters.qiskit_ibm.calibration, qivot.cli.app, qivot.cli.render_compare, "
        "qivot.domain.snapshot, qivot.storage.snapshots, qivot.services.snapshot_service, "
        "qivot.adapters.qiskit_ibm.live, qivot.adapters.qiskit_ibm.redact, "
        "qivot.compare.snapshots, "
        "qivot.services.snapshot_compare_service, qivot.cli.render_snapshot_compare, "
        "qivot.compare.run_snapshot, qivot.services.run_snapshot_compare_service, "
        "qivot.cli.render_run_snapshot_compare, qivot.services.backfill_service, "
        "qivot.adapters.qiskit_ibm.historical, qivot.adapters.qiskit_ibm.extra, "
        "qivot.domain.checks, qivot.compare.checks, qivot.services.check_service, "
        "qivot.cli.render_check; "
        "print(sorted(m for m in sys.modules if m.split('.')[0] in "
        f"{PROVIDER_SDKS!r}))"
    )
    # Scrub the environment so the child cannot pick up an already-imported qiskit
    # through PYTHONPATH or sitecustomize. SYSTEMROOT must survive: on Windows,
    # asyncio imports _overlapped, and Winsock fails with WinError 10106 without it.
    env = {"PYTHONPATH": str(SRC.parent)}
    if (systemroot := os.environ.get("SYSTEMROOT")) is not None:
        env["SYSTEMROOT"] = systemroot
    out = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    assert out.stdout.strip() == "[]"


def test_only_the_mcp_package_imports_the_mcp_sdk() -> None:
    """ADR 0015, section b2: the MCP SDK is a protocol SDK, kept to qivot/mcp like a provider's."""
    bad = [
        f"{path.relative_to(SRC)} imports {module}"
        for path in SRC.rglob("*.py")
        if "mcp" not in path.relative_to(SRC).parts[:1]
        for module in _imported_modules(path)
        if module.split(".")[0] == "mcp"
    ]
    assert bad == []


def test_the_cli_loads_without_the_mcp_sdk() -> None:
    """Every command but qivot mcp works without the mcp extra (ADR 0015, section b1)."""
    code = "import sys; import qivot.cli.app; print('mcp' in sys.modules)"
    env = {"PYTHONPATH": str(SRC.parent), "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True
    )
    assert result.stdout.strip() == "False"


def test_selectors_are_pure() -> None:
    """Selector resolution has no SQL and no provider import (ADR 0009, section 5)."""
    imported = _imported_modules(SRC / "core" / "selectors.py")
    assert {m.split(".")[0] for m in imported} <= {"re", "collections", "typing", "qivot"}
    assert {m for m in imported if m.startswith("qivot")} == {"qivot.core.errors"}


def _package_of(path: Path) -> list[str]:
    """The dotted package of a module under src/ (for resolving relative imports)."""
    return list(path.relative_to(SRC.parent).with_suffix("").parts[:-1])


def _deep_imports(path: Path) -> set[str]:
    """Every module an ``import`` names, at any depth (also inside functions). Relative imports
    under src/ are resolved; ``from X import Y`` also yields ``X.Y``, which may be a module."""
    tree = ast.parse(path.read_text(), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                base = node.module or ""
            elif path.is_relative_to(SRC):
                package = _package_of(path)
                package = package[: len(package) - (node.level - 1)]
                base = ".".join([*package, node.module] if node.module else package)
            else:
                continue
            if base:
                found.add(base)
                found.update(f"{base}.{alias.name}" for alias in node.names)
    return found


def _sources(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.py") if "__pycache__" not in p.parts)


def _names_iqm_sdk_module(module: str) -> bool:
    return module == IQM_SDK_MODULE or module.startswith(IQM_SDK_MODULE + ".")


def test_iqm_sdk_only_in_its_sdk_package() -> None:
    """Only the sdk package imports iqm; in the IQM adapter, no module outside it imports
    any provider SDK (Qiskit is part of the IQM extra)."""
    bad = [
        f"{path.relative_to(SRC)} imports {module}"
        for path in _sources(SRC)
        if not path.is_relative_to(IQM_SDK_PACKAGE)
        for module in _deep_imports(path)
        if module.split(".")[0] == "iqm"
        or (path.is_relative_to(IQM_PACKAGE) and module.split(".")[0] in PROVIDER_SDKS)
    ]
    assert bad == []


def test_iqm_sdk_named_only_by_its_boundary() -> None:
    """Outside the sdk package, only boundary.py imports it, at any depth, or names it in a
    string (``importlib.import_module``); tests/iqm may import it too."""
    bad = []
    for path in _sources(SRC):
        if path.is_relative_to(IQM_SDK_PACKAGE) or path == IQM_BOUNDARY:
            continue
        if any(_names_iqm_sdk_module(m) for m in _deep_imports(path)):
            bad.append(f"{path.relative_to(SRC)} imports {IQM_SDK_MODULE}")
        if IQM_SDK_MODULE in path.read_text():
            bad.append(f"{path.relative_to(SRC)} names {IQM_SDK_MODULE}")
    for path in _sources(TESTS):
        if path.is_relative_to(TESTS / "iqm") or path == Path(__file__):
            continue
        if any(_names_iqm_sdk_module(m) for m in _deep_imports(path)):
            bad.append(f"{path.relative_to(ROOT)} imports {IQM_SDK_MODULE}")
    assert bad == []


def _sdk_free_adapter_modules() -> list[str]:
    """Each adapter's modules that import no provider SDK at module level: the IBM adapter's
    readers of stored JSON, and every IQM module outside its sdk package."""
    modules = []
    for package in sorted((SRC / "adapters").iterdir()):
        if not package.is_dir() or package.name == "__pycache__":
            continue
        for path in _sources(package):
            if path.is_relative_to(IQM_SDK_PACKAGE):
                continue
            tree = ast.parse(path.read_text())
            top = {
                alias.name.split(".")[0]
                for node in tree.body
                if isinstance(node, ast.Import)
                for alias in node.names
            } | {
                node.module.split(".")[0]
                for node in tree.body
                if isinstance(node, ast.ImportFrom) and node.module and node.level == 0
            }
            shared = any(
                isinstance(node, ast.ImportFrom)
                and (node.module or "").startswith("qivot.adapters.qiskit_common")
                for node in tree.body
            )
            if package != IQM_PACKAGE and (top & set(PROVIDER_SDKS) or shared):
                continue  # SDK modules: the IBM adapter's, the shared Qiskit code, its users
            parts = path.relative_to(SRC.parent).with_suffix("").parts
            modules.append(".".join(parts[:-1] if parts[-1] == "__init__" else parts))
    return modules


def test_readers_import_without_provider_sdks() -> None:
    """With every provider SDK blocked, each adapter's SDK-free modules, the registry and the
    CLI import, and no SDK module is loaded."""
    modules = [*_sdk_free_adapter_modules(), "qivot.cli.providers", "qivot.cli.app"]
    assert "qivot.adapters.qiskit_ibm.calibration" in modules
    assert "qivot.adapters.qiskit_ibm.adapter" not in modules
    code = (
        "import sys\n"
        f"for name in {PROVIDER_SDKS!r}:\n"
        "    sys.modules[name] = None\n"
        "import importlib\n"
        f"for module in {modules!r}:\n"
        "    importlib.import_module(module)\n"
        "print(sorted(m for m in sys.modules if m.split('.')[0] in "
        f"{PROVIDER_SDKS!r} and sys.modules[m] is not None))"
    )
    env = {"PYTHONPATH": str(SRC.parent)}
    if (systemroot := os.environ.get("SYSTEMROOT")) is not None:
        env["SYSTEMROOT"] = systemroot
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, env=env, check=False
    )
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "[]"


@functools.cache
def _ibm_adapter_sdk_modules() -> frozenset[str]:
    """The IBM adapter's modules that import the IBM runtime at module level."""
    found = set()
    for path in _sources(SRC / "adapters" / "qiskit_ibm"):
        tree = ast.parse(path.read_text())
        top = _imports_in(
            ast.Module(
                body=[n for n in tree.body if isinstance(n, ast.Import | ast.ImportFrom)],
                type_ignores=[],
            ),
            path,
        )
        if any(m.split(".")[0] in IBM_ONLY_SDKS for m in top):
            found.add(f"qivot.adapters.qiskit_ibm.{path.stem}")
    return frozenset(found)


def _needs_ibm(modules: set[str]) -> bool:
    sdk_modules = _ibm_adapter_sdk_modules() | {"qivot.adapters.qiskit_ibm.QiskitIbmAdapter"}
    return any(m.split(".")[0] in IBM_ONLY_SDKS or m in sdk_modules for m in modules)


def _needs_iqm(modules: set[str]) -> bool:
    return any(m.split(".")[0] == "iqm" or _names_iqm_sdk_module(m) for m in modules)


def _marked(node: ast.FunctionDef | ast.Module, provider: str) -> bool:
    expected = f"pytest.mark.{provider}"
    if isinstance(node, ast.Module):
        return any(
            isinstance(stmt, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in stmt.targets)
            and ast.unparse(stmt.value) == expected
            for stmt in node.body
        )
    return any(ast.unparse(decorator) == expected for decorator in node.decorator_list)


def _imports_in(node: ast.AST, path: Path) -> set[str]:
    found: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Import):
            found.update(alias.name for alias in child.names)
        elif isinstance(child, ast.ImportFrom) and child.module and child.level == 0:
            found.add(child.module)
            found.update(f"{child.module}.{alias.name}" for alias in child.names)
    return found


def test_test_markers_match_sdk_imports() -> None:
    """A test module that imports an IBM SDK module, or the IBM adapter's SDK modules, is
    marked ibm (a function that imports one inside itself may carry the mark instead); every
    module in tests/iqm is marked iqm, and only tests/iqm imports the IQM SDK. A module mark is
    the exact line tests/conftest.py reads. No test skips on a missing SDK."""
    from conftest import module_provider

    bad = []
    for path in _sources(TESTS):
        name = str(path.relative_to(ROOT))
        tree = ast.parse(path.read_text())
        declared = module_provider(path.read_text())
        for provider in ("ibm", "iqm"):
            if _marked(tree, provider) and declared != provider:
                bad.append(
                    f"{name}: its pytestmark line is not 'pytestmark = pytest.mark.{provider}'"
                )
        top_level = _imports_in(
            ast.Module(
                body=[n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))],
                type_ignores=[],
            ),
            path,
        )
        in_iqm = path.is_relative_to(TESTS / "iqm")
        if path.name.startswith("test_"):
            if in_iqm and not _marked(tree, "iqm"):
                bad.append(f"{name}: in tests/iqm but not marked iqm")
            if in_iqm and _needs_ibm(_imports_in(tree, path)):
                bad.append(f"{name}: in tests/iqm but imports the IBM runtime")
            if _needs_iqm(top_level | _imports_in(tree, path)) and not in_iqm:
                bad.append(f"{name}: imports the IQM SDK outside tests/iqm")
            if _needs_ibm(top_level) and not _marked(tree, "ibm"):
                bad.append(f"{name}: imports an IBM SDK module but is not marked ibm")
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.FunctionDef)
                    and _needs_ibm(_imports_in(node, path))
                    and not (_marked(tree, "ibm") or _marked(node, "ibm"))
                ):
                    bad.append(f"{name}: {node.name} imports an IBM SDK module, unmarked")
        if path == Path(__file__):
            continue
        for node in ast.walk(tree):
            # Platform skips (pytest.importorskip("pty"), skipif on sys.platform) are allowed.
            if (
                isinstance(node, ast.Call)
                and ast.unparse(node.func).endswith(("skipif", "importorskip"))
                and SDK_CONDITION.search(
                    " ".join(
                        ast.unparse(a) for a in [*node.args, *(k.value for k in node.keywords)]
                    )
                )
            ):
                bad.append(f"{name}: skips on an SDK: {ast.unparse(node)}")
    assert bad == []
