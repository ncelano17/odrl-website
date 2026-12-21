import datetime as dt
import os
from zoneinfo import ZoneInfo
import pytest
from playwright.sync_api import sync_playwright
from odrl import config, render
from odrl.league import Race

ET = ZoneInfo("America/New_York")


def race(day, track="Somewhere", status="Pending"):
    return Race("premier", 1, track, day, 1, status, "race")


def test_eastern_to_utc():
    now = dt.datetime(2026, 12, 1, tzinfo=ET)
    p = config.SERIES["premier"]
    got = render.upcoming(p, [race(dt.date(2026, 12, 21)), race(dt.date(2027, 3, 15)), race(None), race(dt.date(2026, 12, 7), status="Complete")], now)
    assert [g["starts_at"] for g in got] == ["2026-12-22T02:00:00Z", "2027-03-16T01:00:00Z"]


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        local = "/opt/pw-browsers/chromium"
        b = p.chromium.launch(**({"executable_path": local} if os.path.exists(local) else {"channel": "chrome"}))
        yield b
        b.close()


@pytest.fixture
def home(league, tmp_path, browser):
    league.series["premier"].races.append(race(dt.date(2026, 12, 28), "Chicagoland Speedway"))
    render.site(league, tmp_path, "./", dt.datetime(2026, 12, 21, 12, tzinfo=ET))
    ctx = []
    def open_at(iso, js=True):
        c = browser.new_context(java_script_enabled=js); ctx.append(c)
        c.route("https://**", lambda r: r.abort())
        page = c.new_page()
        if js:
            page.clock.set_fixed_time(iso)
        page.goto(f"file://{tmp_path}/index.html")
        return page
    yield open_at
    for c in ctx:
        c.close()


def test_soonest_is_first(home):
    p = home("2026-12-22T01:00:00Z")
    lead = p.locator(".clock").first.inner_text()
    assert "Next up: Premier" in lead and "Circuit of the Americas" in lead and "01" in lead


def test_racing_now_then_next_race(home):
    assert "Premier is racing now" in home("2026-12-22T02:01:00Z").locator(".clock").first.inner_text()
    p = home("2026-12-22T05:01:00Z")
    assert "Michigan" in p.locator(".clock").first.inner_text()
    assert "Chicagoland" in p.locator(".clock", has_text="Premier").inner_text()


def test_no_races_left(home):
    p = home("2027-06-01T00:00:00Z")
    assert p.get_by_text("No race scheduled").count() == 4
    assert p.locator(".units:visible").count() == 0


def test_works_without_script(home):
    t = home("x", js=False).locator(".clock").first.inner_text()
    assert "Monday, December 21, 9:00 PM ET" in t
