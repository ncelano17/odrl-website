"""Championships on the team pages, counted from the Champions Hall."""
from dataclasses import replace
import re
import make_workbook as mw
from odrl import config, league as lg, render
from test_render import NOW


def build(tmp_path, monkeypatch, rows):
    infos = [replace(t, past=("Iron Legion", "Old Iron Racing")) if t.code == "ILM" else t for t in config.teams()]
    monkeypatch.setattr(config, "teams", lambda: infos)
    wb = mw.history()
    for i, row in enumerate(rows):
        mw.put(wb["Champions Hall"], 3 + i, 2, row)
    render.site(lg.build(mw.season(), wb, {}), tmp_path, "/", NOW)

    def page(p):
        raw = (tmp_path / "teams" / p / "index.html").read_text()
        raw = raw[raw.index('<section class="titles">'):] if "titles" in raw else ""
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw.split("</section>")[0])).strip()
    return page


def test_titles_count_for_the_team_the_driver_raced_for(tmp_path, monkeypatch):
    grm = next(t.name for t in config.teams() if t.code == "GRM")
    page = build(tmp_path, monkeypatch, [
        ["NXT", 1, "Ace", "Iron Legion Motorsports", "Iron Legion Motorsports"],
        ["Premier", 2, "Bob", "Old Iron Racing", grm],  # the team's old name
        ["NXT", 3, "Cat", "Some Old Team", "iron legion motorsports"],
        ["Trucks", 1, "Dan", "N/A", "N/A"]])
    assert page("ilm") == ("Championships 2 drivers' championships Bob Premier Season 2 Ace NXT Season 1 "
                           "2 owners' championships NXT Seasons 1, 3 Includes championships won as Old Iron Racing.")
    assert page("grm") == "Championships 0 drivers' championships 1 owners' championship Premier Season 2"


def test_no_titles_says_zero_and_solo_has_no_section(tmp_path, monkeypatch):
    page = build(tmp_path, monkeypatch, [["NXT", 1, "Ace", "Solo drivers", "N/A"]])
    assert page("ilm") == "Championships 0 drivers' championships 0 owners' championships"
    if (tmp_path / "teams/solo").exists():
        assert page("solo") == ""


def test_the_real_team_list_has_the_older_names():
    past = {r["code"]: r["past"] for r in config._csv("teams.csv")}
    assert past["TBR"] == "Thunderbolt Racing"  # its own name, written shorter
    assert past["Seven One Five"] == "Dirty South Racing|Dawg House Racing"  # 715 inherits their championships


def test_retired_teams_are_listed_on_the_teams_page(tmp_path, monkeypatch):
    build(tmp_path, monkeypatch, [
        ["NXT", 1, "Ace", "Iron Legion Motorsports", "Old Iron Racing"],  # both still racing
        ["NXT", 2, "Bob", "Gone Racing", "Long Gone Racing"],
        ["NXT", 3, "Cat", "gone racing", "Long Gone Racing"],
        ["Trucks", 1, "Dan", "N/A", None],
        ["Trucks", 2, "Eve", "Long Gone Racing", "Long Gone Racing"]])
    raw = (tmp_path / "teams/index.html").read_text()
    raw = raw[raw.index("Retired teams</h2>"):]
    rows = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r)).strip() for r in re.findall(r"<tr>(.*?)</tr>", raw, re.S)]
    assert rows == ["Team Drivers' titles Owners' titles",
                    "Long Gone Racing 1 Eve, Trucks Season 2 3 NXT Seasons 2, 3 Trucks Season 2",
                    "Gone Racing 2 Cat, NXT Season 3 Bob, NXT Season 2 0"]


def test_no_retired_teams_no_section(tmp_path, monkeypatch):
    build(tmp_path, monkeypatch, [["NXT", 1, "Ace", "Iron Legion Motorsports", "N/A"]])
    assert "Retired teams" not in (tmp_path / "teams/index.html").read_text()
