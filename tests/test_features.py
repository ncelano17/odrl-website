"""The ticker, driver tags, team strip, search and sorting."""
import datetime as dt
from dataclasses import replace
import pytest
import make_workbook as mw
from odrl import config, league as lg, render
from test_countdown import browser  # noqa: F401
from test_render import NOW


@pytest.fixture
def pages(tmp_path, browser, monkeypatch):  # noqa: F811
    teams = [replace(t, logo="grm.webp") if t.code == "GRM" else t for t in config.teams()]
    monkeypatch.setattr(config, "teams", lambda: teams)
    render.site(lg.build(mw.season(), mw.history(), {}), tmp_path, "http://localhost:4173/", NOW)
    ctx = []

    def serve(route):
        path = route.request.url.removeprefix("http://localhost:4173/").split("?")[0]
        f = tmp_path / path / "index.html" if path == "" or path.endswith("/") else tmp_path / path
        route.fulfill(path=f) if f.is_file() else route.abort()

    def go(path, width=1280, **options):
        c = browser.new_context(viewport={"width": width, "height": 800}, **options); ctx.append(c)
        c.set_default_timeout(5000)
        c.route("https://**", lambda r: r.abort())
        c.route("http://localhost:4173/**", serve)
        p = c.new_page()
        p.faults = []
        p.on("pageerror", lambda e: p.faults.append(str(e)))
        p.goto("http://localhost:4173/" + path)
        return p
    yield go
    for c in ctx:
        c.close()


def shift(p):
    return p.evaluate("new DOMMatrix(getComputedStyle(document.querySelector('.tape ul')).transform).e")


def test_ticker_runs_pauses_and_stays_paused(pages):
    p = pages("premier/")
    assert "Premier" in p.locator(".tape ul").first.inner_text() and "NXT" not in p.locator(".tape ul").first.inner_text()
    p.mouse.move(5, 700)
    a = shift(p); p.wait_for_timeout(300)
    assert shift(p) < a
    p.get_by_role("button", name="Pause").click()
    p.mouse.move(5, 700)
    a = shift(p); p.wait_for_timeout(200)
    assert shift(p) == a
    p.reload()
    assert p.get_by_role("button", name="Play", exact=True).is_visible()
    assert not p.faults


def test_ticker_covers_every_raced_series_elsewhere_and_fills_the_width(pages):
    p = pages("teams/", width=1920)
    first = p.locator(".tape ul").first.inner_text()
    assert "Premier" in first and "NXT" in first and "Trucks" not in first
    assert p.evaluate("[...document.querySelectorAll('.tape ul')].slice(1).reduce((n, u) => n + u.offsetWidth, 0) >= document.querySelector('.tape').clientWidth")
    assert p.evaluate("[...document.querySelectorAll('.tape ul')].slice(1).every(u => u.inert)")


@pytest.mark.parametrize("options", [{"reduced_motion": "reduce"}, {"java_script_enabled": False}])
def test_ticker_holds_still(pages, options):
    p = pages("premier/", **options)
    assert p.locator(".tape ul").count() == 1 and not p.locator(".ticker button").is_visible()


def test_driver_tags(pages):
    p = pages("premier/r03/")
    row = p.locator("tbody tr").first
    assert row.locator(".badge img").get_attribute("src").endswith("grm.webp") and row.locator(".no").inner_text()
    sub = p.locator("tbody tr", has_text="Substitute")
    assert sub.locator(".no").count() == 0


def test_find_and_sort(pages):
    p = pages("premier/")
    rows = lambda: [x.strip() for x in p.locator(".sortable tbody tr:visible th a").all_inner_texts()]
    start = rows()
    p.get_by_label("Find a driver").fill("BOLT")
    assert rows() == ["[SMS]Bolt"] and "1 of" in p.get_by_role("status").inner_text()
    p.get_by_label("Find a driver").fill("zzz")
    assert rows() == [] and "No driver" in p.get_by_role("status").inner_text()
    p.get_by_label("Find a driver").fill("")
    head = p.locator(".sortable thead")
    head.get_by_role("button", name="Driver", exact=True).click()
    assert rows() == sorted(start, key=str.lower)
    head.get_by_role("button", name="Points", exact=True).click()
    assert rows()[0] == start[0]
    head.get_by_role("button", name="Points", exact=True).click()
    assert rows()[-1] == start[0]
    head.get_by_role("button", name="Pos", exact=True).click()
    assert rows() == start
    assert not p.faults


def test_strip_shows_gaps_and_skips_grand_national(pages):
    p = pages("premier/")
    items = p.locator(".strip li").all_inner_texts()
    assert "pts" in items[0] and "\N{MINUS SIGN}" in items[1]
    assert pages("gn/").locator(".strip").count() == 0


@pytest.mark.parametrize("path", ["", "premier/", "premier/r03/", "gn/", "drivers/ace/", "teams/grm/"])
def test_no_sideways_scroll_on_a_phone(pages, path):
    p = pages(path, width=360)
    assert p.evaluate("document.documentElement.scrollWidth") <= 360


def test_driver_stays_in_view_when_the_standings_scroll_on_a_phone(pages):
    p = pages("premier/", width=390)
    p.evaluate("document.querySelector('.sortable').parentNode.scrollLeft = 400")
    assert p.evaluate("document.querySelector('.sortable tbody th').getBoundingClientRect().left") >= 0


def test_start_and_parks_are_counted_in_points_races_only(pages):
    p = pages("premier/")
    heads = p.locator(".sortable thead th").all_inner_texts()
    i = heads.index("Start & parks")
    assert heads[i - 1] == "Starts"
    count = lambda who: p.locator(".sortable tbody tr", has_text=who).locator("td, th").nth(i).inner_text()
    assert count("Cat") == "1" and count("Ace") == "0"  # Ace parked in a duel, which is not a points race
    assert "Start and park" in pages("premier/r03/").locator("tbody tr", has_text="Cat").inner_text()
    assert "Start & parks" in pages("drivers/cat/").locator("main").inner_text()
