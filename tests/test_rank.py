"""Places gained since the last race, and power rankings."""
import datetime as dt
import re
import pytest
from odrl import rank, render
from odrl.league import Driver, Penalty, Race, Result, SeriesData, person
from test_countdown import browser  # noqa: F401
from test_render import NOW


def series(races, pens=(), kind="race"):
    """races: a list of finishing orders, each a list of (tag, points[, 'sub'])."""
    done = [Race("nxt", n, "Bristol", dt.date(2026, 12, n), 100, "Complete", kind,
                 results=[Result(i, x[0], "", x[1], x[1], is_sub=len(x) > 2) for i, x in enumerate(r, 1)]) for n, r in enumerate(races, 1)]
    s = SeriesData("nxt", [], [], done, [Penalty(*p) for p in pens])
    t = rank._table(s.races, s.penalties)
    order = sorted(t, key=lambda k: ([-v for v in t[k]], k))
    s.drivers = [Driver(n, k, "", "", "", 1, *t[k]) for n, k in enumerate(order, 1)]
    return s


def test_places_gained_lost_and_new():
    s = series([[("a", 45), ("b", 36), ("c", 35)], [("c", 45), ("b", 36), ("d", 35), ("a", 5)]])
    assert [d.tag for d in s.drivers] == ["c", "b", "a", "d"]
    assert rank.moves(s) == {"c": 2, "b": 0, "a": -2, "d": "new"}


def test_no_moves_after_one_race():
    assert rank.moves(series([[("a", 45), ("b", 36)]])) == {}


def test_substitute_points_do_not_count():
    s = series([[("a", 45), ("b", 36)], [("b", 45, "sub"), ("a", 36)]])
    assert rank.moves(s) == {"a": 0, "b": 0}


def test_a_full_tie_is_not_a_move():
    s = series([[("a", 30), ("b", 30)], [("b", 30), ("a", 30)], [("a", 30), ("b", 30)], [("b", 30), ("a", 30)]])
    s.drivers.reverse()
    for n, d in enumerate(s.drivers, 1):
        d.rank = n  # the sheet settled the tie the other way
    s.races[2].kind = s.races[3].kind = "race"
    before = rank._table(s.races[:2], [])
    assert before["a"] == before["b"]
    s.races.pop(2)
    s.races[-1].results = [Result(3, "a", "", 30, 30), Result(4, "b", "", 30, 30)]
    s.drivers[0].points = s.drivers[1].points = 90
    assert rank.moves(s) == {"a": 0, "b": 0}


@pytest.mark.parametrize("round_, lead_moved", [(1, 0), (None, 0), (2, 1)])
def test_penalty_counts_from_its_own_round(round_, lead_moved):
    # a: 45+36=81 minus 20; b: 36+30=66. A round 2 penalty is what dropped a, so b gained a place this week.
    s = series([[("a", 45), ("b", 36)], [("a", 36), ("b", 30)]], [("a", round_, 20)])
    assert s.drivers[0].tag == "b" and rank.moves(s)["b"] == lead_moved


def test_no_arrows_when_results_do_not_add_up_to_the_standings():
    s = series([[("a", 45), ("b", 36)], [("b", 45), ("a", 36)]])
    s.drivers[0].points += 2000  # as when the playoffs reset the points
    assert rank.moves(s) == {} and not rank.adds_up(s)


def test_power_counts_the_newest_race_most_and_skips_a_single_missed_race():
    s = series([[("a", 45), ("b", 36), ("c", 35)], [("c", 45), ("b", 36), ("a", 10)]])
    got = {p.tag: p for p in rank.power(s)}
    assert [p.tag for p in rank.power(s)] == ["c", "b", "a"]
    assert got["c"].recent == pytest.approx((5 * 45 + 4 * 35) / 9)
    assert got["c"].move == 2 and got["a"].move == -2 and got["c"].finishes == [1, 3]
    s = series([[("a", 45), ("b", 36)], [("b", 45)]])
    a = next(p for p in rank.power(s) if p.tag == "a")
    assert a.recent == 45 and a.finishes == [None, 1]


def score(attended, tag="a"):
    """The recent pace of a driver who gets 40 points in each race marked 1 (oldest first) and misses the others."""
    s = series([[("b", 20)] + ([(tag, 40)] if x == "1" else []) for x in attended])
    return next(p for p in rank.power(s) if p.tag == tag).recent


def test_missing_races_in_a_row_drops_a_driver():
    assert score("11111") == score("11110") == score("10101") == 40
    assert score("11100") == pytest.approx(40 * (3 + 2 + 1) / 15)
    assert score("11000") < score("11100") < score("10011") < 40
    assert score("1001111") == pytest.approx(40 * 14 / 15)  # the older of the two missed races is outside the last five


def test_a_start_and_park_counts_like_a_missed_race():
    def ranked(parked, races=5):
        s = series([[("b", 20), ("a", 40)] for _ in range(races)])
        for n in parked:
            s.races[n - 1].results[1].parked = True
        return {p.tag: p for p in rank.power(s)}
    assert ranked([5])["a"].recent == ranked([])["a"].recent == 40  # one is skipped
    assert ranked([4, 5])["a"].recent == pytest.approx(40 * (3 + 2 + 1) / 15)  # two in a row count as zeros
    assert ranked([5])["a"].finishes == ["parked", 2, 2, 2, 2]
    assert "a" not in ranked([1, 2], races=2)  # someone who has only parked hasn't raced yet
    s = series([[("b", 20), ("a", 40)]] * 4 + [[("b", 20)]])
    s.races[3].results[1].parked = True  # parked, then missed
    assert next(p for p in rank.power(s) if p.tag == "a").recent == pytest.approx(40 * (3 + 2 + 1) / 15)


def test_the_score_is_40_season_40_recent_and_20_results():
    # c wins both: best at everything. b is 2nd twice, a 3rd twice
    got = {p.tag: p for p in rank.power(series([[("c", 45), ("b", 36), ("a", 35)]] * 2))}
    assert got["c"].score == pytest.approx(100)
    assert got["b"].score == pytest.approx(80 * 36 / 45 + 20 * 3 / 8)  # a win is 5, a top 5 is 2, a top 10 is 1
    s = series([[("a", 40), ("b", 20)], [("b", 40), ("a", 20)]])
    got = {p.tag: p for p in rank.power(s)}
    assert (got["a"].season, got["b"].season) == (30, 30)
    assert got["a"].recent == pytest.approx((5 * 20 + 4 * 40) / 9) and got["b"].recent == pytest.approx((5 * 40 + 4 * 20) / 9)


def test_season_pace_reaches_past_the_last_five_races():
    s = series([[("a", 60), ("b", 10)]] + [[("b", 30), ("a", 30)]] * 5)
    got = {p.tag: p for p in rank.power(s)}
    assert got["a"].recent == got["b"].recent == 30 and got["a"].season == 35 and got["b"].season == pytest.approx(160 / 6)


def test_stage_points_get_a_fifth_more():
    s = series([[("a", 45), ("b", 45)]])
    x = s.races[0].results[1]
    x.stage1, x.stage2, x.total = 10, 5, 45
    assert {p.tag: p.season for p in rank.power(s)} == {"a": 45, "b": 48}


def staged():
    """a: 10+5, 4, then parks; b: 0, 9, misses; c: a substitute's 8, then 2."""
    s = series([[("a", 45), ("b", 36), ("c", 35, "sub")], [("b", 45), ("a", 36), ("c", 30)], [("c", 45), ("a", 1)]])
    for n, tag, one, two in ((1, "a", 10, 5), (1, "c", 8, None), (2, "a", None, 4), (2, "b", 9, None), (2, "c", 2, None)):
        x = next(x for x in s.races[n - 1].results if x.tag == tag)
        x.stage1, x.stage2 = one, two
    s.races[2].results[1].parked = True
    return s


def test_stage_points_add_up_over_the_season_without_substitute_races():
    assert rank.stage_points(staged()) == {"a": 19, "b": 9, "c": 2}


def test_average_stage_points_is_per_race_driven():
    assert {p.tag: p.stage for p in rank.power(staged())} == {"a": 9.5, "b": 4.5, "c": 1}


def test_stage_points_show_only_where_there_are_stages(league, tmp_path):
    s = staged()
    for key in ("nxt", "gn"):
        league.series[key].drivers, league.series[key].races, league.series[key].penalties = s.drivers, s.races, []
    render.site(league, tmp_path, "/", NOW)

    def cells(html, head):
        table = html.split("<table")[1].split("</table>")[0]
        heads = [re.sub("<[^>]+>", "", h) for h in re.findall("<th scope=\"col\".*?</th>", table)]
        rows = [re.findall("<t[dh].*?</t[dh]>", r) for r in table.split("<tbody>")[1].split("<tr>")[1:]]
        return head in heads and {re.search(r">([abc])</a>", r[2])[1]: re.sub("<[^>]+>", "", r[heads.index(head)]) for r in rows if len(r) > 2}
    power = (tmp_path / "power/index.html").read_text()
    board = lambda key: power.split(f'id="{key}"')[1].split("</section>")[0]  # noqa: E731
    assert cells((tmp_path / "nxt/index.html").read_text().split('data-view="drivers"')[1], "Stage pts") == {"a": "19", "b": "9", "c": "2"}
    assert cells(board("nxt"), "Avg stage pts") == {"a": "9.5", "b": "4.5", "c": "1.0"}
    assert "Stage pts" not in (tmp_path / "gn/index.html").read_text() and "Avg stage pts" not in board("gn")
    assert 'colspan="7"' in board("nxt") and 'colspan="6"' in board("gn")


def test_results_count_wins_top_fives_top_tens_stage_wins_and_poles():
    s = series([[(f"d{i}", 60 - i) for i in range(1, 13)]])
    s.races[0].stage_winners, s.races[0].pole = [(1, "D6"), (2, "d11")], "d2"
    got = {p.tag: p.results for p in rank.power(s)}
    assert [got[f"d{i}"] for i in (1, 2, 5, 6, 10, 11, 12)] == [8, 4, 3, 2, 1, 1, 0]


def test_missed_races_and_start_and_parks_count_the_same_in_every_part():
    def a(attended, parked=()):
        s = series([[("a", 40), ("b", 20)] if x == "1" else [("b", 20)] for x in attended])
        for n in parked:
            s.races[n - 1].results[0].parked = True
            s.races[n - 1].stage_winners, s.races[n - 1].pole = [(1, "a")], "a"
        p = next(p for p in rank.power(s) if p.tag == "a")
        return p.season, p.recent, p.results
    assert a("1111") == a("1110") == a("1111", [4]) == (40, 40, 8)  # one is skipped, and nothing earned while parking counts
    assert a("1100") == a("1111", [3, 4]) and a("1100")[0] == 20 and a("1100")[2] == 4
    assert a("1110", [3]) == a("1100")


def test_ties_go_to_the_driver_higher_in_points():
    s = series([[("a", 40), ("b", 40)], [("b", 40), ("a", 40)]], [("a", 1, 5)])
    s.races[0].results[1].pos = s.races[1].results[1].pos = 1
    assert [(p.tag, p.points_rank) for p in rank.power(s)] == [("b", 1), ("a", 2)]


def test_a_series_with_nothing_but_zeros():
    assert [p.score for p in rank.power(series([[(f"d{i}", 0) for i in range(12)]]))][-1] == 0


def test_the_power_page_marks_a_start_and_park(league, tmp_path):
    s = series([[("a", 45), ("b", 36)], [("a", 45), ("b", 36)]])
    s.races[1].results[1].parked = True
    league.series["nxt"].drivers, league.series["nxt"].races, league.series["nxt"].penalties = s.drivers, s.races, []
    render.site(league, tmp_path, "/", NOW)
    assert '<abbr title="Start and park">S&amp;P</abbr>' in (tmp_path / "power/index.html").read_text()


def test_recent_pace_uses_only_the_last_five_races_and_real_races():
    s = series([[("old", 60), ("a", 1)]] + [[("a", 30), ("b", 20)]] * 5)
    old = next(p for p in rank.power(s) if p.tag == "old")
    assert old.recent == 0 < old.score and len(old.finishes) == 5
    assert rank.power(series([[("a", 45)]], kind="duel")) == []


def test_pages(league, tmp_path, browser):  # noqa: F811
    s = league.series["premier"]
    next(x for r in s.races if r.round == 3 for x in r.results if x.tag == "[SMS]Bolt").total = 43
    last = next(r for r in s.races if r.round == 4)
    last.status, last.results = "Complete", [Result(1, "[SMS]Bolt", "GRM", 45, 45), Result(2, "Ace", "GRM", 1, 1)]
    points = rank._table(rank.points_races(s), s.penalties)
    for d in s.drivers:
        d.points = points.get(person(d.tag), [0])[0]
    s.drivers.sort(key=lambda d: (d.rank is None, -d.points))
    for n, d in enumerate(s.drivers, 1):
        d.rank = d.rank and n
    miss = Race("premier", 9, "Bristol", dt.date(2026, 12, 14), 1, "Complete", "race", results=[Result(1, "Cat", "ILM", 0, 0)])
    s.races.insert(s.races.index(last), miss)  # so the page shows missed races too
    render.site(league, tmp_path, "http://localhost:4173/", NOW)
    c = browser.new_context(viewport={"width": 390, "height": 800})
    c.route("https://**", lambda r: r.abort())

    def serve(route):
        f = tmp_path / route.request.url.removeprefix("http://localhost:4173/").split("#")[0].split("?")[0]
        f = f / "index.html" if f.is_dir() else f
        route.fulfill(path=f) if f.is_file() else route.abort()
    c.route("http://localhost:4173/**", serve)
    p = c.new_page()
    p.set_default_timeout(4000)
    p.goto("http://localhost:4173/premier/")
    heads = p.locator(".sortable thead th").all_inner_texts()
    assert heads[:3] == ["Pos", "Move", "Driver"]
    first = p.locator(".sortable tbody tr").first
    assert "Bolt" in first.inner_text() and first.locator(".up").text_content().split() == ["Up", "▲", "2"]  # was 3rd: Cat had the same points and a win
    p.get_by_role("button", name="Move", exact=True).click()
    assert "Bolt" in p.locator(".sortable tbody tr").first.inner_text()
    p.goto("http://localhost:4173/power/")
    assert "[SMS]Bolt" in p.locator("#premier tbody tr").first.inner_text()
    assert p.locator("#trucks").count() == 0
    assert p.evaluate("document.documentElement.scrollWidth") <= 390
    c.close()


def test_the_whole_series_is_ranked(league, tmp_path):
    s = series([[(f"driver{n:02d}", 60 - n) for n in range(1, 34)]])
    league.series["nxt"].drivers, league.series["nxt"].races, league.series["nxt"].penalties = s.drivers, s.races, []
    render.site(league, tmp_path, "/", NOW)
    board = (tmp_path / "power/index.html").read_text().split('id="nxt"')[1].split("</section>")[0]
    assert all(f">driver{n:02d}</a>" in board for n in range(1, 34))


def bubble_series(done=4, total=18, key="nxt", drivers=14):
    order = [(f"d{i:02}", 60 - 2 * i) for i in range(1, drivers + 1)]
    s = series([order] * done)
    s.key = key
    s.races += [Race(key, n, f"Track {n}", dt.date(2027, 1, 1), 100, "Pending", "race") for n in range(done + 1, total + 1)]
    for d in s.drivers:
        d.starts = done
    return s


def test_bubble_counts_from_tenth_place():
    b = rank.bubble(bubble_series())
    assert (b.track, b.left) == ("Track 10", 6)
    assert [d.rank for d, _ in b.inside] == list(range(1, 11)) and [d.rank for d, _ in b.outside] == [11, 12, 13, 14]
    assert [g for _, g in b.outside] == [8, 16, 24, 32]  # 2 points a race over 4 races
    assert b.inside[-1][1] == 8 and b.inside[-2][1] == 16


def test_premier_duels_do_not_count_towards_the_ten_races():
    s = bubble_series()
    s.races.insert(0, Race("nxt", 0, "Daytona Duel 1", None, None, "Complete", "duel", results=[Result(1, "d01", "", 45, 45)]))
    assert rank.bubble(s).track == "Track 10" and rank.bubble(s).left == 6


def test_a_driver_without_enough_starts_gives_the_place_up():
    s = bubble_series(done=9)
    s.drivers[1].starts = 4  # one race left, so 5 at most
    b = rank.bubble(s)
    assert s.drivers[1] not in [d for d, _ in b.inside] and b.inside[-1][0].rank == 11
    assert b.outside[0] == (s.drivers[1], None) and b.outside[1][1] == 18


def test_no_bubble_without_playoffs_or_once_they_start():
    assert rank.bubble(bubble_series(key="gn")) is None
    assert rank.bubble(bubble_series(done=11)) is None
    assert rank.bubble(bubble_series(done=0)) is None
    assert rank.bubble(bubble_series(drivers=9)) is None
    s = bubble_series()
    s.drivers[0].points += 2000
    assert rank.bubble(s) is None
    assert rank.bubble(bubble_series(done=10)).left == 0


def test_bubble_and_behind_on_the_page(league, tmp_path, browser):  # noqa: F811
    league.series["nxt"] = bubble_series(drivers=18)
    long = "A very long gamertag that would not fit"
    league.series["nxt"].drivers[10].tag = long
    for r in league.series["nxt"].races[:4]:
        r.results[10].tag = long
    render.site(league, tmp_path, "http://localhost:4173/", NOW)
    c = browser.new_context(viewport={"width": 390, "height": 800})
    c.route("https://**", lambda r: r.abort())

    def serve(route):
        f = tmp_path / route.request.url.removeprefix("http://localhost:4173/").split("#")[0].split("?")[0]
        f = f / "index.html" if f.is_dir() else f
        route.fulfill(path=f) if f.is_file() else route.abort()
    c.route("http://localhost:4173/**", serve)
    p = c.new_page()
    p.set_default_timeout(4000)
    p.goto("http://localhost:4173/nxt/")
    p.get_by_role("button", name="Playoff bubble").click()
    ends = lambda q: [x.split()[-1] for x in p.locator(q + " tbody tr").all_inner_texts()]  # noqa: E731
    assert ends(".bubble .in") == ["+40", "+32", "+24", "+16", "+8"]
    assert ends(".bubble .out") == ["\u22128", "\u221216", "\u221224", "\u221232", "\u221240"]
    assert p.evaluate("Math.max(...[...document.querySelectorAll('.bubble .two table')].map(t => t.getBoundingClientRect().right))") <= 370
    assert not p.locator(".bubble details table").is_visible()
    p.locator(".bubble summary").click()
    assert ends(".bubble details") == ["\u221248", "\u221256", "\u221264"]
    p.get_by_role("button", name="Driver standings").click()
    behind = lambda: [r.locator("td").nth(3).inner_text() for r in p.locator(".sortable tbody tr").all()[:3]]  # noqa: E731
    assert behind() == ["Leader", "\u22128", "\u221216"]
    p.get_by_role("button", name="Behind", exact=True).click()
    assert behind() == ["Leader", "\u22128", "\u221216"]
    p.get_by_role("button", name="Behind", exact=True).click()
    assert behind()[0] == "\u2212136"
    assert p.evaluate("document.documentElement.scrollWidth") <= 390
    c.close()
    assert "Playoff bubble" not in (tmp_path / "gn/index.html").read_text()
