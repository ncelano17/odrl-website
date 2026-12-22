import datetime as dt
import re
from html.parser import HTMLParser
from zoneinfo import ZoneInfo
import pytest
import make_workbook as mw
from odrl import config, league as lg, render

NOW = dt.datetime(2026, 12, 21, 18, 0, tzinfo=ZoneInfo("America/New_York"))


@pytest.fixture
def site(league, tmp_path):
    render.site(league, tmp_path, "/odrl/", NOW)
    return tmp_path


def text(site, page):
    raw = (site / page).read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", "", raw, flags=re.S)))


class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.found = []
    def handle_starttag(self, tag, attrs):
        self.found += [v for k, v in attrs if k in ("href", "src")]


def test_every_link_resolves(site):
    pages = list(site.rglob("*.html"))
    assert len(pages) > 15
    for p in pages:
        links = Links(); links.feed(p.read_text(encoding="utf-8"))
        for link in links.found:
            if link.startswith(("https://", "#")):
                continue
            assert link.startswith("/odrl/"), (p, link)
            t = site / link.split("#")[0].split("?")[0].removeprefix("/odrl/")
            assert (t / "index.html").exists() if link.split("#")[0].endswith("/") else t.exists(), (p, link)


def test_slug_collisions():
    taken = {}
    assert len({render.slug(t, taken) for t in ["[SMS]Erehart", "SMS Erehart", "!!!", "???"]}) == 4


def test_addresses_do_not_depend_on_standings_order(tmp_path):
    got = []
    for order in (["[SMS]Zed", "SMS Zed"], ["SMS Zed", "[SMS]Zed"]):
        wb = mw.season()
        wb["Premier Standings"]["B9"], wb["Premier Standings"]["B10"] = order
        got.append({p["tag"]: p["slug"] for p in render._people(lg.build(wb, mw.history(), {})).values()})
    assert got[0] == got[1]


def test_odd_gamertags_are_escaped(tmp_path):
    wb = mw.season()
    wb["Premier Standings"]["B9"] = "<b>x</b>"
    render.site(lg.build(wb, mw.history(), {}), tmp_path, "/", NOW)
    raw = (tmp_path / "premier/index.html").read_text()
    assert "&lt;b&gt;x&lt;/b&gt;" in raw and "<b>x</b>" not in raw


def test_standings_show_every_driver(site):
    t = text(site, "premier/index.html")
    assert all(x in t for x in ["Ace", "[SMS]Bolt", "Cat", "Dot", "Nick Z"])
    assert "Ace leads by 20 points" in t


def test_series_page_links_done_races_and_shows_penalties(site):
    raw = (site / "premier/index.html").read_text()
    assert "/odrl/premier/r03/" in raw and "/odrl/premier/r04/" not in raw
    assert "Points penalties" in raw


def test_tie_and_no_races(league):
    s = league.series["premier"]
    s.drivers[1].points = 63
    assert render.headline(s) == "Ace and [SMS]Bolt are tied on 63 points"
    s.drivers[1].points = 62
    assert render.headline(s) == "Ace leads by 1 point"
    assert render.headline(league.series["trucks"]) == "Trucks has not raced yet"


def test_race_page(site):
    t = text(site, "premier/r03/index.html")
    assert "Ace wins at Nashville" in t and "Pole Ace" in t and "Substitute" in t
    assert "Stage" not in text(site, "gn/r01/index.html")


def test_driver_page_covers_every_series(site):
    t = text(site, "drivers/ace/index.html")
    assert "Premier" in t and "NXT" in t and "Grand National" in t and "12" in t
    assert (site / "drivers/guest/index.html").exists()


def test_teams(site):
    t = text(site, "teams/index.html")
    assert "Iron Legion Motorsports" in t and "New Team" in t
    t = text(site, "teams/ilm/index.html")
    assert "Affiliate" in t and "Substitute" in t and "Dot" in t and "2nd of 2" in t
    assert "\N{EN DASH}" in t


def test_preview_banner(site, league, tmp_path, monkeypatch):
    assert 'content="noindex"' in (site / "index.html").read_text() and "Preview" in text(site, "index.html")
    monkeypatch.setattr(config, "PREVIEW", False)
    render.site(league, tmp_path / "b", "/", NOW)
    raw = (tmp_path / "b/index.html").read_text()
    assert "noindex" not in raw and "Preview" not in raw


def test_footer_and_join(site):
    assert "December 21, 2026, 6:00 PM ET" in text(site, "index.html")
    assert config.JOIN_LINK in (site / "index.html").read_text()


def test_history(site):
    t = text(site, "history/index.html")
    assert "Over 26 seasons of racing" in t and "2 drivers have combined for 15 wins" in t and "Catty1" in t
    assert "more than anyone else" not in t  # the headline is about the league, not one driver


def test_subline(league):
    s = league.series["premier"]
    assert render.subline(s) == "One points race is done."
    s.races.append(s.races[2])
    assert render.subline(s) == "2 points races are done, and Ace has won them all."


def test_flagged_finish_has_no_points_and_no_page(tmp_path):
    from test_read import flagged
    wb = mw.season(); flagged(wb)
    render.site(lg.build(wb, mw.history(), {}), tmp_path, "/", dt.datetime(2026, 12, 21, 20, tzinfo=dt.timezone.utc))
    page = (tmp_path / "premier/r03/index.html").read_text()
    row = page.split(">Gusst<")[1].split("</tr>")[0]
    assert "–" in row and ">0<" not in row
    assert not (tmp_path / "drivers/gusst").exists()


def test_teams_are_alphabetical_with_solo_drivers_last(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "teams", lambda: [config.TeamInfo(c, c, (), n, "#ffffff", "") for c, n in
                        [("Solo", "Aardvark solo"), ("GRM", "Thunder"), ("ILM", "iron Legion")]])
    wb = mw.season()
    wb["Team Rosters "]["C10"] = "Solo"
    render.site(lg.build(wb, mw.history(), {}), tmp_path, "/", NOW)
    names = re.findall(r"Aardvark solo|Thunder|iron Legion", (tmp_path / "teams/index.html").read_text())
    assert list(dict.fromkeys(names)) == ["iron Legion", "Thunder", "Aardvark solo"]


def test_all_time_wins_say_they_include_this_season(site):
    for page in ("history/index.html", "teams/ilm/index.html", "drivers/ace/index.html"):
        assert "including Season 14 so far" in text(site, page), page


def test_champion_without_an_owner_shows_a_dash(tmp_path):
    wb = mw.history()
    wb["Champions Hall"]["F3"] = None
    render.site(lg.build(mw.season(), wb, {}), tmp_path, "/", NOW)
    champs = (tmp_path / "history/index.html").read_text().split("Champions Hall</h2>")[1]
    assert "<td>\N{EN DASH}</td>" in champs


def test_a_team_without_a_logo_shows_its_letters_in_colour_on_black(site):
    for page in ("teams/index.html", "teams/ilm/index.html", "premier/index.html"):
        raw = (site / page).read_text()
        assert re.search(r'class="(plate|badge)[^"]*" style="color: #ffcdd2"', raw) and not re.search(r'class="(plate|badge)[^"]*" style="background', raw)


def test_champions_show_the_drivers_team_in_small_print_under_the_name(tmp_path):
    season, history = mw.season(), mw.history()
    ch = history["Champions Hall"]
    for i, v in enumerate(["NXT", 1, "Solo Ace", "N/A", "N/A"]):
        ch.cell(4, 2 + i, v)
    for i, v in enumerate(["NXT", 2, "Blank Ace"]):
        ch.cell(5, 2 + i, v)
    render.site(lg.build(season, history, {}), tmp_path, "/", NOW)
    raw = (tmp_path / "history/index.html").read_text()
    table = raw[raw.index("Champions Hall</h2>"):]
    assert '<th scope="row">xAcex<small class="under">Some Team</small></th>' in table
    assert '<th scope="row">Solo Ace</th>' in table and '<th scope="row">Blank Ace</th>' in table
    assert table.count('scope="col"') == 3  # no column of its own
