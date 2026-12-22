"""Clicking a driver slides their page in over the one you are on."""
import pytest
from test_countdown import browser  # noqa: F401
from test_features import pages  # noqa: F401


def settle(p):
    p.wait_for_function("!document.querySelector('.panel').getAnimations().length")


def is_open(p):
    return p.evaluate("!!document.querySelector('.panel[open]')")


def shut(p):
    p.wait_for_function("!document.querySelector('.panel[open]')")


@pytest.mark.parametrize("path, row", [("premier/", ".sortable tbody"), ("power/", "#premier tbody")])
def test_a_driver_slides_in_and_the_page_stays_put(pages, path, row):  # noqa: F811
    p = pages(path)
    link = p.locator(row).get_by_role("link", name="Ace", exact=True)
    link.scroll_into_view_if_needed()
    where, url, left = p.evaluate("scrollY"), p.url, p.locator("h1").first.bounding_box()["x"]
    link.click()
    d = p.get_by_role("dialog", name="Ace")
    d.locator("dl.stats").first.wait_for()
    settle(p)
    assert d.locator("h1").inner_text() == "Ace" and "Average finish" in d.inner_text()
    box = d.bounding_box()
    assert box["x"] > 400 and round(box["x"] + box["width"]) == 1280 and box["height"] == 800
    assert p.url == url and p.locator("#main h1").bounding_box()["x"] == left  # nothing jumps behind it
    d.get_by_role("button", name="Close").click()
    assert "slideout" in p.evaluate("document.querySelector('.panel').getAnimations().map(a => a.animationName)")
    shut(p)
    assert p.evaluate("scrollY") == where and p.evaluate("document.activeElement.textContent") == "Ace" and not p.faults


def test_every_way_to_close(pages):  # noqa: F811
    p = pages("premier/")
    ace = p.locator(".sortable tbody").get_by_role("link", name="Ace", exact=True)
    for close in (lambda: p.keyboard.press("Escape"), lambda: p.mouse.click(100, 400), lambda: p.go_back()):
        ace.click()
        p.locator(".panel h1").wait_for(); settle(p)
        close()
        shut(p)
        assert p.url.endswith("/premier/")
    ace.click()  # and it opens again afterwards, with the next driver's details
    p.locator(".panel h1").wait_for(); settle(p); p.keyboard.press("Escape"); shut(p)
    p.locator(".sortable tbody").get_by_role("link", name="Cat", exact=True).click()
    p.locator(".panel h1", has_text="Cat").wait_for()
    assert p.locator(".panel h1").count() == 1 and not p.faults


def test_back_from_a_page_opened_in_the_panel_returns_to_the_panel(pages):  # noqa: F811
    p = pages("premier/")
    p.locator(".sortable tbody").get_by_role("link", name="Ace", exact=True).click()
    p.locator(".panel").get_by_role("link", name="Nashville").click()
    p.wait_for_url("**/premier/r03/")
    p.go_back()
    p.locator(".panel h1", has_text="Ace").wait_for()
    p.keyboard.press("Escape"); shut(p)
    assert p.url.endswith("/premier/")


def test_the_full_page_is_still_there(pages):  # noqa: F811
    p = pages("premier/")
    p.locator(".sortable tbody").get_by_role("link", name="Ace", exact=True).click()
    p.locator(".panel").get_by_role("link", name="Open full page").click()
    p.wait_for_url("**/drivers/ace/")
    p = pages("premier/", java_script_enabled=False)
    p.locator(".sortable tbody").get_by_role("link", name="Ace", exact=True).click()
    p.wait_for_url("**/drivers/ace/")


def test_a_page_that_will_not_load_opens_the_normal_way(pages):  # noqa: F811
    p = pages("premier/")
    p.evaluate("() => { window.fetch = () => Promise.reject(new Error('offline')); }")
    p.locator(".sortable tbody").get_by_role("link", name="Ace", exact=True).click()
    p.wait_for_url("**/drivers/ace/")


def test_on_a_phone_it_fills_the_screen_and_fits(pages):  # noqa: F811
    p = pages("premier/", width=390, reduced_motion="reduce")
    p.locator(".sortable tbody").get_by_role("link", name="Ace", exact=True).click()
    p.locator(".panel h1").wait_for()
    assert p.locator(".panel").bounding_box()["width"] == 390
    assert p.evaluate("(e => e.scrollWidth - e.clientWidth)(document.querySelector('.panel'))") <= 0
    p.keyboard.press("Escape"); shut(p)


@pytest.mark.parametrize("path, pick", [("premier/", ".sortable tbody"), ("teams/", ".teams"), ("premier/", ".strip")])
def test_teams_slide_in_too(pages, path, pick):  # noqa: F811
    p = pages(path)
    url = p.url
    p.locator(pick + ' a[href$="/teams/ilm/"]').first.click()
    d = p.get_by_role("dialog", name="Iron Legion Motorsports")
    d.locator("table").first.wait_for(); settle(p)
    assert "Premier drivers" in d.inner_text() and p.url == url
    assert not d.get_by_role("link", name="All teams").is_visible()  # closing does that job
    p.keyboard.press("Escape"); shut(p)
    assert not p.faults


def test_moving_between_a_team_and_its_drivers_stays_in_the_panel(pages):  # noqa: F811
    p = pages("premier/")
    head = lambda name: p.locator(".panel h1", has_text=name).wait_for()
    start = p.evaluate("history.length")
    p.locator('.sortable tbody a[href$="/teams/ilm/"]').first.click(); head("Iron Legion")
    p.locator(".panel").get_by_role("link", name="Cat", exact=True).first.click(); head("Cat")
    assert p.url.endswith("/premier/")
    p.go_back(); head("Iron Legion")
    p.locator(".panel").get_by_role("link", name="Cat", exact=True).first.click(); head("Cat"); settle(p)
    p.get_by_role("button", name="Close").click(); shut(p)  # closes the lot, not one step
    assert p.evaluate("history.state") is None and p.evaluate("history.length") == start + 2
    assert p.url.endswith("/premier/") and not p.faults
