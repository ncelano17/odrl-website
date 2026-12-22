"""The series page: driver standings, owner standings, playoff bubble and schedule, one tab at a time."""
import pytest
from test_countdown import browser  # noqa: F401
from test_features import pages  # noqa: F401
from test_render import NOW, site  # noqa: F401


def shown(p):
    return p.locator("[data-view]:visible").evaluate_all("v => v.map(e => e.dataset.view)")


def tab(p, name):
    return p.locator(".pick").get_by_role("button", name=name, exact=True)


def test_one_tab_at_a_time(pages):  # noqa: F811
    p = pages("premier/")
    assert shown(p) == ["drivers"] and tab(p, "Driver standings").get_attribute("aria-pressed") == "true"
    for name, view in (("Owner standings", "owners"), ("Schedule", "schedule")):
        tab(p, name).click()
        assert shown(p) == [view] and p.url.endswith("#" + view) and tab(p, name).get_attribute("aria-pressed") == "true"
    p.reload()
    assert shown(p) == ["schedule"]
    tab(p, "Driver standings").click()
    assert shown(p) == ["drivers"] and "#" not in p.url and not p.faults


def test_a_tab_only_for_what_the_series_has(site):  # noqa: F811
    for key in ("premier", "nxt", "gn"):
        html = (site / key / "index.html").read_text()
        assert html.count('data-view="bubble"') == html.count('data-show="bubble"')
    assert ">Manufacturer standings</button>" in html


def test_penalties_sit_with_the_standings_they_changed(pages):  # noqa: F811
    p = pages("premier/", java_script_enabled=False)
    who = {v: p.locator(f"[data-view={v}] table.pens tbody th").all_inner_texts() for v in ("drivers", "owners")}
    assert who == {"drivers": ["Ace"], "owners": ["ILM"]}


def test_without_javascript_everything_shows(pages):  # noqa: F811
    p = pages("premier/", java_script_enabled=False)
    assert {"drivers", "owners", "schedule"} <= set(shown(p)) and p.locator(".pick").is_hidden()


def test_back_from_a_driver_returns_to_the_same_tab(pages):  # noqa: F811
    p = pages("premier/#owners")
    p.locator("[data-view=owners] a").first.click()
    p.locator(".panel").first.wait_for()
    p.go_back()
    assert shown(p) == ["owners"]
    p.go_forward()
    p.wait_for_timeout(300)
    assert p.locator("[data-view=owners]").get_attribute("hidden") is None and not p.faults


@pytest.mark.parametrize("view", ["", "#owners", "#bubble", "#schedule"])
def test_it_fits_a_phone(pages, view):  # noqa: F811
    p = pages("premier/" + view, width=390)
    assert p.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
