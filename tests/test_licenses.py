"""License grades come from the Licenses tab, one per driver per series."""
import make_workbook as mw
import pytest
from odrl import league as lg, render, tables
from test_countdown import browser  # noqa: F401
from test_features import pages  # noqa: F401
from test_render import NOW, site, text  # noqa: F401


def test_grades_are_read_for_each_series(league):
    assert league.licenses["premier"] == {"ace": "A", "[sms]bolt": "B"}  # the grade beside a blank name belongs to nobody
    assert league.licenses["nxt"] == {"ace": "B"} and league.licenses["trucks"] == {"cat": "C"}
    assert league.licenses["gn"] == {"ace": "D", "guest": "C"}


def test_a_respelled_driver_keeps_the_grade():
    data = lg.build(mw.season(), mw.history(), {}, {"[SMS]Bolt": "Bolt"})
    assert data.licenses["premier"]["bolt"] == "B"


def test_a_wrong_grade_is_left_out_and_reported_without_a_name():
    wb = mw.season()
    wb["Licenses"]["B11"] = "Q"
    data = lg.build(wb, mw.history(), {})
    assert "ace" not in data.licenses["premier"]
    assert [w for w in data.warnings if "Licenses" in w] == ["Licenses, row 11: a Premier license is not A, B, C or D, so it isn't shown."]


def test_a_changed_layout_stops():
    wb = mw.season()
    wb["Licenses"]["E10"] = "Grade"
    with pytest.raises(tables.LayoutError, match="Licenses"):
        lg.build(wb, mw.history(), {})
    wb = mw.season()
    wb["Licenses"]["D9"] = "Trucks"
    with pytest.raises(tables.LayoutError, match="Licenses"):
        lg.build(wb, mw.history(), {})


def test_pages_show_grades(site):  # noqa: F811
    premier = (site / "premier/index.html").read_text()
    assert premier.count('class="grade a"') == 2 and premier.count('class="grade b"') == 2  # one driver each, and the key
    assert "What the licenses mean" in premier
    assert 'class="grade' in (site / "teams/grm/index.html").read_text()
    ace = text(site, "drivers/ace/index.html")
    assert "License: A in Premier, B in NXT, D in Grand National" in ace
    assert "C license" in text(site, "drivers/cat/index.html")
    assert "C license" in text(site, "drivers/guest/index.html")
    assert "license" not in text(site, "drivers/dot/index.html").casefold()


def test_sorting_puts_the_best_license_first_and_blanks_last(pages):  # noqa: F811
    p = pages("premier/")
    head = p.locator(".sortable thead").get_by_role("button", name="License", exact=True)
    col = lambda: [x.strip() for x in p.locator(".sortable tbody tr td.lic").all_inner_texts()]
    head.click()
    assert col() == ["A", "B", "\N{EN DASH}", "\N{EN DASH}", "\N{EN DASH}"]
    head.click()
    assert col()[:2] == ["B", "A"] and not p.faults


@pytest.mark.parametrize("path", ["premier/", "gn/"])
def test_standings_fit_on_a_computer(pages, path):  # noqa: F811
    p = pages(path)
    assert p.evaluate("(e => e.scrollWidth - e.clientWidth)(document.querySelector('.sortable').parentNode)") == 0
