"""The made-up IQM quality-metric sets (IQM-2): committed files equal the generator's output,
and every file says it is made up. Provider-free."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "iqm_quality_metrics"
GENERATOR = ROOT / "scripts" / "generate_iqm_quality_metrics.py"


def generator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("generate_iqm_quality_metrics", GENERATOR)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def test_the_committed_files_equal_the_generator_output() -> None:
    gen = generator()
    documents = gen.documents()
    committed = {p.name for p in FIXTURES.glob("*.json")}
    assert committed == set(documents)
    for name, document in documents.items():
        assert (FIXTURES / name).read_text(encoding="utf-8") == gen.text(document), name


@pytest.mark.parametrize("name", sorted(p.name for p in FIXTURES.glob("*.json")))
def test_every_file_says_it_is_made_up(name: str) -> None:
    text = (FIXTURES / name).read_text(encoding="utf-8")
    assert text.startswith('{\n "qivot_made_up": "MADE-UP DATA')
    assert load(name)["qivot_made_up"].startswith("MADE-UP DATA for Qivot's tests.")


def test_the_readme_says_the_data_is_made_up() -> None:
    readme = (FIXTURES / "README.md").read_text(encoding="utf-8")
    assert readme.startswith("# Made-up IQM quality-metric sets\n\n**MADE-UP DATA.**")


def test_every_time_is_an_invented_one_in_2030() -> None:
    for path in FIXTURES.glob("set_*.json"):
        document = load(path.name)
        times = [document["created_timestamp"], document["end_timestamp"]]
        times += [o["created_timestamp"] for o in document["observations"]]
        assert all(t is None or t.startswith("2030-") for t in times), path.name


def test_one_created_time_per_set() -> None:
    for path in FIXTURES.glob("set_*.json"):
        document = load(path.name)
        created = {o["created_timestamp"] for o in document["observations"]}
        assert created == {document["created_timestamp"]}, path.name


def test_the_sets_hold_the_cases_the_step_asks_for() -> None:
    a, b = load("set_a.short.json"), load("set_b.short.json")
    names_a = {o["dut_field"] for o in a["observations"]}
    names_b = {o["dut_field"] for o in b["observations"]}
    assert "characterization.model.QB5.t2_echo_time" in names_a - names_b  # missing
    assert any(o["invalid"] for o in b["observations"])  # an invalid value
    assert load("set_invalid.short.json")["invalid"] is True  # an invalid set
    assert load("set_not_finalized.short.json")["end_timestamp"] is None
    assert any(o["uncertainty"] is not None for o in a["observations"])
    assert any(":" in n for n in names_a)  # suffixes
    assert "made_up.name.that_no_parser_reads" in names_a  # an unknown name
    converted = load("set_a.converted.json")["observations"][0]
    assert converted["source"] == {"type": "source_not_loaded"}
    assert converted["tags"] == ["tags_not_loaded"]
