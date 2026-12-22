"""One schedule for the whole league, filtered by series."""
import datetime as dt
import pytest
import make_workbook as mw
from odrl import league as lg, render
from odrl.league import Race
from test_countdown import browser  # noqa: F401
from test_features import pages  # noqa: F401
from test_render import NOW, site, text  # noqa: F401


def add(league, key, n, track, day, status="Pending"):
    league.series[key].races.append(Race(key, n, track, day, 100, status, "race"))


def test_races_are_in_order_and_split_by_whether_they_have_run(league):
    add(league, "nxt", 2, "Late", dt.date(2027, 1, 3))
    add(league, "nxt", 3, "Unscored", dt.date(2026, 12, 20))
    add(league, "nxt", 4, "Someday", None)
    coming, done = render.schedule(league, NOW)
    # tonight's race hasn't started, a race with no date goes last
    assert [(title, [x["r"].track for x in rows]) for title, rows in coming] == [
        ("December 2026", ["Circuit of the Americas", "Michigan Speedway"]), ("January 2027", ["Late"]), ("Date to be announced", ["Someday"])]
    tracks = [x["r"].track for _, rows in done for x in rows]
    assert tracks[:4] == ["Unscored", "Lime Rock Park", "Bristol Motor Speedway", "Nashville Superspeedway"]
    assert tracks[-2:] == ["Daytona Duel 1", "Daytona Qualifier"] and done[-1][0] == "Before the season"
    assert [x["next"] for _, rows in coming for x in rows] == [True, True, True, False]


def test_two_races_on_one_night_go_in_start_order(league):
    add(league, "gn", 2, "Early", dt.date(2026, 12, 26))
    coming, _ = render.schedule(league, NOW)
    assert [x["r"].track for x in coming[0][1]] == ["Circuit of the Americas", "Early", "Michigan Speedway"]


def test_the_page(site):  # noqa: F811
    t = text(site, "schedule/index.html")
    assert "Mon, Dec 21" in t and "9:00 PM" in t and "Won by Ace" in t
    raw = (site / "schedule/index.html").read_text()
    assert 'href="/odrl/premier/r03/"' in raw and 'aria-current="page">Schedule' in raw
    assert 'href="/odrl/schedule/#nxt"' in (site / "nxt/index.html").read_text()
    assert "No scored results" in t  # the sheet's own wording when a race has no normal status


def test_a_finished_season_says_so(tmp_path):
    wb = mw.season()
    data = lg.build(wb, mw.history(), {})
    for s in data.series.values():
        s.races = [r for r in s.races if r.done]
    render.site(data, tmp_path, "/", NOW)
    assert "No more races are scheduled." in text(tmp_path, "schedule/index.html")


def shown(p):
    return {x for x in p.locator(".race:visible").evaluate_all("a => a.map(e => e.dataset.series)")}


def test_filter(pages):  # noqa: F811
    p = pages("schedule/")
    assert shown(p) == {"premier", "nxt", "trucks", "gn"}
    p.get_by_role("button", name="Trucks").click()
    assert shown(p) == {"trucks"} and p.url.endswith("#trucks")
    assert p.get_by_role("button", name="Trucks").get_attribute("aria-pressed") == "true"
    assert p.locator(".month:visible").evaluate_all("a => a.every(m => m.querySelector('.race:not([hidden])'))")  # no empty months
    p.reload()
    assert shown(p) == {"trucks"}
    p.get_by_role("button", name="NXT").click()
    assert "No more NXT races are scheduled." in p.locator("#main").inner_text()
    p.get_by_role("button", name="All").click()
    assert len(shown(p)) == 4 and "#" not in p.url and not p.faults
    p.goto("http://localhost:4173/nxt/")
    p.get_by_role("button", name="Schedule", exact=True).click()
    p.get_by_role("link", name="See the full schedule").click()
    p.locator('.pick [data-show=nxt][aria-pressed=true]').wait_for()
    assert shown(p) == {"nxt"}


def test_without_javascript_every_race_shows(pages):  # noqa: F811
    p = pages("schedule/", java_script_enabled=False)
    assert len(shown(p)) == 4 and p.locator(".pick").is_hidden()


@pytest.mark.parametrize("width", [390, 1280])
def test_it_fits(pages, width):  # noqa: F811
    p = pages("schedule/", width=width)
    assert p.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
