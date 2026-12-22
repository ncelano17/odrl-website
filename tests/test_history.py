"""The history page: all-time wins and the Champions Hall, one view at a time."""
import pytest
import make_workbook as mw
from odrl import league as lg, render
from test_countdown import browser  # noqa: F401
from test_features import pages  # noqa: F401
from test_render import NOW


@pytest.fixture
def full(monkeypatch):
    """Enough winners that the list has to be cut short."""
    wb = mw.history()
    ws = wb["All Time Wins List"]
    for i in range(30):
        mw.put(ws, 6 + i, 2, [4 + i, f"DRIVER{i}", f"Driver{i}", 3 if i < 1 else 2, 2, 0, 0, 0, 0, 0])
    monkeypatch.setattr(mw, "history", lambda: wb)


def rows(p, view):
    return p.locator(f"[data-view={view}] tbody tr:visible").count()


def test_one_view_at_a_time(full, pages):  # noqa: F811
    p = pages("history/")
    wins, champs = p.get_by_role("button", name="All-time wins"), p.get_by_role("button", name="Champions Hall")
    assert rows(p, "wins") == 25 and rows(p, "champions") == 0 and wins.get_attribute("aria-pressed") == "true"
    champs.click()
    assert rows(p, "wins") == 0 and rows(p, "champions") == 1 and champs.get_attribute("aria-pressed") == "true"
    assert p.url.endswith("#champions")
    p.reload()
    assert rows(p, "champions") == 1 and p.evaluate("scrollY") == 0
    wins.click()
    assert rows(p, "wins") == 25 and "#" not in p.url and not p.faults


def test_the_rest_of_the_wins_list_opens_and_closes(full, pages):  # noqa: F811
    p = pages("history/")
    p.get_by_role("button", name="Show all 32 drivers").click()
    assert rows(p, "wins") == 32
    p.get_by_role("button", name="Show the top 25").click()
    assert rows(p, "wins") == 25 and not p.faults


def test_a_short_list_has_no_button(pages):  # noqa: F811
    p = pages("history/")
    assert rows(p, "wins") == 2 and p.get_by_role("button", name="Show all").count() == 0


def test_without_javascript_everything_shows(full, pages):  # noqa: F811
    p = pages("history/", java_script_enabled=False)
    assert rows(p, "wins") == 32 and rows(p, "champions") == 1 and p.locator(".pick").is_hidden()


def test_tied_drivers_share_a_rank(full, pages):  # noqa: F811
    p = pages("history/")
    assert p.locator("[data-view=wins] tbody tr td:first-child").all_inner_texts()[:5] == ["1", "2", "2", "4", "4"]


@pytest.mark.parametrize("width", [390, 1280])
def test_it_fits(full, pages, width):  # noqa: F811
    p = pages("history/#champions", width=width)
    assert p.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
    assert p.locator("[data-view=champions] .scroll").evaluate("e => e.scrollWidth - e.clientWidth") <= 0  # nothing cut off on a phone


def test_the_headline_counts_the_seasons_in_the_champions_hall(tmp_path):
    wb = mw.history()
    ch = wb["Champions Hall"]
    for i, row in enumerate([["NXT", 1, "Ace"], ["NXT", 2, "Ace"], ["NXT", 2, "Ace"], ["Trucks", 1, None]]):  # a repeat, and one not decided yet
        mw.put(ch, 4 + i, 2, row)
    render.site(lg.build(mw.season(), wb, {}), tmp_path, "/", NOW)
    assert "<h1>3 seasons of racing</h1>" in (tmp_path / "history/index.html").read_text()
