"""License grades come from the Licenses tab. A driver has one, whatever they race in."""
import make_workbook as mw
import pytest
from odrl import league as lg, render, tables
from test_countdown import browser  # noqa: F401
from test_features import pages  # noqa: F401
from test_render import NOW, site, text  # noqa: F401


def test_a_driver_has_one_grade_whichever_series_it_is_typed_in(league):
    # the grade beside a blank name belongs to nobody, and Ace's blank in Grand National doesn't matter
    assert league.licenses == {"ace": "A", "[sms]bolt": "B", "cat": "C", "guest": "C"}
    assert league.grade(" ACE") == "A" and league.grade("Dot") is None


def test_a_respelled_driver_keeps_the_grade():
    data = lg.build(mw.season(), mw.history(), {}, {"[SMS]Bolt": "Bolt"})
    assert data.licenses["bolt"] == "B"


def test_grades_that_disagree_use_the_first_and_are_reported_without_a_name():
    wb = mw.season()
    wb["Licenses"]["E11"] = "D"
    data = lg.build(wb, mw.history(), {})
    assert data.licenses["ace"] == "A"
    assert [w for w in data.warnings if "Licenses" in w] == ["Licenses, row 11: a NXT license differs from the one this driver has in an earlier series, which is the one shown."]


def test_a_wrong_grade_is_left_out_and_reported_without_a_name():
    wb = mw.season()
    wb["Licenses"]["B13"] = "Q"
    data = lg.build(wb, mw.history(), {})
    assert "[sms]bolt" not in data.licenses
    assert [w for w in data.warnings if "Licenses" in w] == ["Licenses, row 13: a Premier license is not A, B, C or D, so it isn't shown."]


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
    assert text(site, "drivers/ace/index.html").count("A license") == 1
    assert (site / "gn/index.html").read_text().count('class="grade a"') == 2  # blank in the sheet's Grand National list
    assert "C license" in text(site, "drivers/cat/index.html")
    assert "C license" in text(site, "drivers/guest/index.html")
    assert "license" not in text(site, "drivers/dot/index.html").casefold()


def test_sorting_puts_the_best_license_first_and_blanks_last(pages):  # noqa: F811
    p = pages("premier/")
    head = p.locator(".sortable thead").get_by_role("button", name="License", exact=True)
    col = lambda: [x.strip() for x in p.locator(".sortable tbody tr td.lic").all_inner_texts()]
    head.click()
    assert col() == ["A", "B", "C", "\N{EN DASH}", "\N{EN DASH}"]  # C was typed under Trucks
    head.click()
    assert col()[:3] == ["C", "B", "A"] and not p.faults


@pytest.mark.parametrize("path", ["premier/", "gn/"])
def test_standings_fit_on_a_computer(pages, path):  # noqa: F811
    p = pages(path)
    assert p.evaluate("(e => e.scrollWidth - e.clientWidth)(document.querySelector('.sortable').parentNode)") == 0
