"""A team can be run by a parent team, as High Line is by Iron Legion."""
import make_workbook as mw
import pytest
from odrl import config, league as lg, render
from test_render import NOW


@pytest.fixture
def pages(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "teams", lambda: [
        config.TeamInfo("ILM", "ILM", (), "Iron Legion", "#ffcdd2", ""),
        config.TeamInfo("HLM", "HLM", ("HLM/ILM",), "High Line", "#ff8a80", "", "ILM")])
    league = lg.build(mw.season(), mw.history(), {})
    render.site(league, tmp_path, "/", NOW)
    return league, lambda p: (tmp_path / p / "index.html").read_text()


def test_the_truck_team_is_separate_from_its_parent(pages):
    league, _ = pages
    by = {t.code: t for t in league.teams}
    assert {s.series for s in by["HLM"].seats} == {"trucks"}
    assert "trucks" not in {s.series for s in by["ILM"].seats}
    assert league.series["trucks"].owners[0].team == "HLM" and league.series["nxt"].owners[0].team == "ILM"


def test_the_pages_link_to_each_other(pages):
    _, page = pages
    assert 'Trucks team of <a href="/teams/ilm/">Iron Legion</a>' in page("teams/hlm")
    assert 'Parent team of <a href="/teams/hlm/">High Line</a> in Trucks' in page("teams/ilm")
    assert "Parent team" not in page("teams/hlm") and "Trucks team of" not in page("teams/ilm")
    assert "Trucks team of Iron Legion" in page("teams")


def test_real_settings_link_high_line_to_iron_legion():
    from conftest import REAL
    t = {x.code: x for x in REAL["teams"]()}
    assert t["HLM"].parent == "ILM" and t["HLM"].name == "High Line Motorsports" and "HLM/ILM" in t["HLM"].also
    assert (config.ROOT / "odrl/static/logos" / t["HLM"].logo).exists()
