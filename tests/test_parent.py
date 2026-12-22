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


def test_the_truck_team_is_shown_on_its_parents_page(pages):
    _, page = pages
    ilm = page("teams/ilm")
    assert "Partnered with High Line in Trucks" in ilm and "Trucks drivers" in ilm and "NXT drivers" in ilm
    assert ilm.count('<strong class="banner">High Line</strong>') == 2  # over the owner points and over the drivers
    assert 'Trucks drivers</h2><strong class="banner">High Line</strong>' in ilm  # beside the heading
    assert "3 drivers" in ilm


def test_it_has_no_page_or_card_of_its_own(pages, tmp_path):
    _, page = pages
    assert not (tmp_path / "teams/hlm").exists()
    assert "/teams/hlm/" not in page("teams") and page("teams").count("<strong>High Line") == 0
    assert '<a href="/teams/ilm/">HLM</a>' in page("trucks")


def test_a_team_whose_parent_has_no_drivers_keeps_its_page(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "teams", lambda: [config.TeamInfo("HLM", "HLM", ("HLM/ILM",), "High Line", "#ff8a80", "", "Gone")])
    render.site(lg.build(mw.season(), mw.history(), {}), tmp_path, "/", NOW)
    assert "High Line" in (tmp_path / "teams/hlm/index.html").read_text()


def test_real_settings_link_high_line_to_iron_legion():
    from conftest import REAL
    t = {x.code: x for x in REAL["teams"]()}
    assert t["HLM"].parent == "ILM" and t["HLM"].name == "High Line Motorsports" and "HLM/ILM" in t["HLM"].also
    assert (config.ROOT / "odrl/static/logos" / t["HLM"].logo).exists()


def test_new_styles_get_a_new_address(monkeypatch, tmp_path):
    import re
    import shutil
    here = tmp_path / "code"
    shutil.copytree(render.HERE, here)
    monkeypatch.setattr(render, "HERE", here)
    league = lg.build(mw.season(), mw.history(), {})

    def links(out):
        render.site(league, tmp_path / out, "/", NOW)
        pages = [f.read_text() for f in (tmp_path / out).rglob("*.html")]
        found = {x for p in pages for x in re.findall(r'"/static/[a-z]+\.(?:css|js)[^"]*"', p)}
        assert all("?v=" in x for x in found)
        return {x for x in found if "site.css" in x}

    first, same = links("a"), links("b")
    (here / "static/site.css").write_text("body{}")
    assert len(first) == 1 and first == same and links("c") != first
