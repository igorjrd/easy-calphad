import json
import sys
from pathlib import Path

import pytest
from calphad_ipywidget import DatabaseCatalog
from pycalphad import Database, equilibrium
from pycalphad import variables as v

from easy_calphad import CATALOG, DATABASES_VARIABLE, app, cli

SOURCES = DatabaseCatalog.from_any(CATALOG).sources


@pytest.fixture(scope="module")
def databases():
    return {s.location[-len("mc_fe_v2062.tdb") :][:5]: Database(s.read()) for s in SOURCES}


def test_catalog_lists_three_readable_databases(databases):
    assert sorted(databases) == ["mc_al", "mc_fe", "mc_ni"]


@pytest.mark.parametrize(
    ("database", "elements", "fraction", "temperature", "expected"),
    [
        ("mc_ni", ["NI", "AL"], {"AL": 0.25}, 1000, "GAMMA_PRIME"),
        ("mc_ni", ["NI", "AL"], {"AL": 0.50}, 1000, "NIAL"),
        ("mc_al", ["AL", "CU"], {"CU": 0.02}, 600, "THETA_AL2CU"),
        ("mc_fe", ["FE", "C"], {"C": 0.01}, 1200, "FCC_A1"),
    ],
)
def test_known_equilibria(databases, database, elements, fraction, temperature, expected):
    db = databases[database]
    conditions = {v.T: temperature, v.P: 101325, v.N: 1}
    conditions.update({v.X(element): value for element, value in fraction.items()})
    result = equilibrium(db, [*elements, "VA"], list(db.phases), conditions)
    assert expected in result.Phase.values.ravel()


@pytest.mark.parametrize("database", ["mc_fe", "mc_ni"])
def test_disordered_b2_has_the_energy_of_bcc(databases, database):
    conditions = {v.T: 1000, v.P: 101325, v.N: 1, v.X("CR"): 0.3}
    energies = [
        equilibrium(databases[database], ["FE", "CR", "VA"], [phase], conditions).GM.values.item()
        for phase in ("BCC_A2", "BCC_B2")
    ]
    assert energies[0] == pytest.approx(energies[1], abs=1)


def test_app_opens_the_first_bundled_database():
    widget = app()
    assert not widget.state.get("error")
    widget.select_elements("FE", "C")
    assert widget.set_one_axis(composition={"C": 0.2}).system


def test_own_database_comes_first(monkeypatch, tmp_path):
    own = tmp_path / "own.tdb"
    own.write_bytes((CATALOG.parent / "mc_al_v2037.tdb").read_bytes())
    monkeypatch.setenv(DATABASES_VARIABLE, json.dumps([str(own)]))
    widget = app()
    widget.select_elements("AL", "SC")  # only the aluminium database has Sc


def test_command_line(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.tdb").write_text("")
    for prefix in ([], ["start"], ["run"]):
        args = cli.parse_args([*prefix, "a.tdb", "--port", "9000", "--no-browser"])
        assert args.command == "start"
        assert args.databases == [str(tmp_path / "a.tdb")]
        assert cli.command(args)[-3:] == [str(cli.NOTEBOOK), "--port=9000", "--no-browser"]
    assert cli.parse_args([]).databases == []
    lab = cli.parse_args(["lab"])
    assert cli.command(lab)[2:4] == ["jupyterlab", str(cli.LAB_COPY)]
    with pytest.raises(SystemExit):
        cli.parse_args(["missing.tdb"])


def test_voila_template_is_installed():
    notebook = json.loads(cli.NOTEBOOK.read_text(encoding="utf-8"))
    template = notebook["metadata"]["voila"]["template"]
    installed = Path(sys.prefix) / "share" / "jupyter" / "voila" / "templates" / template
    assert (installed / "index.html.j2").is_file()
