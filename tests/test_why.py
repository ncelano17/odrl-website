"""The short summaries under the power rankings, written from the race results."""
import datetime as dt
import re
import pytest
from odrl import rank, render, why
from odrl.league import Driver, Race, Result, SeriesData, person
from test_countdown import browser  # noqa: F401
from test_features import pages  # noqa: F401
from test_render import NOW, site  # noqa: F401

TRACKS = ["Daytona International Speedway", "Nashville Superspeedway", "Bristol Motor Speedway", "Lime Rock Park", "Michigan Speedway"]


def series(**runs):
    """runs: a driver's races in order, each a finish, 'P' for a start and park, 'S' for a substitute drive, or None."""
    races = []
    for n in range(max(map(len, runs.values()))):
        res = []
        for tag, r in runs.items():
            v = r[n] if n < len(r) else None
            if v is not None:
                pos = v if isinstance(v, int) else 30
                pts = 45 if pos == 1 else 37 - pos + 1 if v != "P" else 1
                res.append(Result(pos, tag, "", pts, pts, parked=v == "P", is_sub=v == "S"))
        races.append(Race("nxt", n + 1, TRACKS[n], dt.date(2026, 12, n + 1), 100, "Complete", "race", results=res))
    s = SeriesData("nxt", [], [], races, [])
    t = rank._table(races, [])
    s.drivers = [Driver(n, k, "", "", "", 1, *t[person(k)]) for n, k in enumerate(sorted((k for k in runs if person(k) in t), key=lambda k: ([-v for v in t[person(k)]], k)), 1)]
    return s


def said(s, tag):
    return why.summaries(s, rank.power(s))[tag]


def test_a_winner():
    t = said(series(Ace=[2, 1, 3], Bob=[1, 2, 9]), "Ace")
    assert t.startswith("Ace won at Nashville and has three top 5s in three races, with an average finish of 2.0. ")
    assert "Three straight top 5s" in t


def test_wins_stages_and_poles_are_counted():
    s = series(Ace=[1, 1, 20], Bob=[2, 2, 1])
    s.races[0].stage_winners = [(1, "ACE"), (2, "Ace")]
    s.races[1].pole = "Ace"
    assert said(s, "Ace").startswith("Ace won at Daytona and Nashville and has two stage wins and a pole in three races, ")
    assert "The latest finish was 20th at Bristol, well down from 1st at Nashville." in said(s, "Ace")


def test_no_top_tens():
    t = said(series(Ace=[1, 1, 1], Cat=[20, 15, 12]), "Cat")
    assert "Cat is still looking for a first top 10 after three races, with a best of 12th at Bristol and an average finish of 15.7." in t
    assert "The last three finishes keep getting better, from 20th at Daytona to 12th at Bristol." in t


def test_one_race():
    assert said(series(Ace=[1, 1], Dan=[None, 8]), "Dan").startswith("Dan has one full race this season, 8th at Nashville.")


def test_a_single_start_and_park_is_skipped():
    t = said(series(Ace=[1, 1, 1], Cat=[4, 6, "P"]), "Cat")
    assert "The start and park at Bristol is skipped, so it does not count against the score." in t


def test_two_races_away_count_as_zeros():
    s = series(Ace=[1, 1, 1], Cat=[4, None, "P"], Dan=[5, "S", None])
    assert "With no full race since Daytona, the last two races count as zeros and pull the score down." in said(s, "Cat")
    assert "With no race of their own since Daytona," in said(s, "Dan")  # a substitute did race, for someone else


def test_the_leader_and_the_chaser():
    s = series(Ace=[1, 1, 1], Bob=[2, 2, 2])
    rows = rank.power(s)
    gap = f"{round(rows[0].score, 1) - round(rows[1].score, 1):.1f}"
    assert said(s, "Ace").endswith(f"Ace has the best season pace, recent pace and results in NXT, and leads Bob by {gap}.")
    assert said(s, "Bob").endswith(f"Season pace ranks 2nd in NXT and recent pace 2nd, with a score {gap} behind Ace.")


def test_far_apart_from_the_points():
    runs = {f"D{i}": [i, i, i, i, i] for i in range(2, 12)}
    s = series(Ace=[None, 1, None, 1, None], **runs)
    assert re.search(r"Missed races cost points, so Ace is only \d+th in the standings[.]", said(s, "Ace"))


def test_everyone_gets_two_or_three_sentences_from_facts_only(site, league):  # noqa: F811
    for k, s in league.series.items():
        rows = rank.power(s)
        out = why.summaries(s, rows)
        assert set(out) == {p.tag for p in rows}
        for tag, t in out.items():
            assert 2 <= len(re.findall(r"[.](?= |$)", t)) <= 3, t
            assert "None" not in t and "  " not in t


def test_the_top_five_are_open_and_the_rest_open_on_a_tap(pages, monkeypatch):  # noqa: F811
    monkeypatch.setattr(why, "OPEN", 1)
    p = pages("power/")
    sec = p.locator("#premier")
    n = sec.locator("tr.why").count()
    assert n > 1 and n == sec.locator("button.whybtn").count()
    before = sec.locator("tr.why:visible").count()
    b = sec.locator("button.whybtn").last
    was = b.get_attribute("aria-expanded")
    b.click()
    assert b.get_attribute("aria-expanded") != was and abs(sec.locator("tr.why:visible").count() - before) == 1
    assert not p.faults


def test_without_javascript_every_summary_shows(pages):  # noqa: F811
    p = pages("power/", java_script_enabled=False)
    assert p.locator("#premier tr.why:visible").count() == p.locator("#premier tr.why").count() > 0
    assert p.locator("button.whybtn:visible").count() == 0


def test_a_summary_fits_a_phone(pages):  # noqa: F811
    p = pages("power/", width=390)
    box = p.locator("#premier tr.why:visible p").first.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 390
    assert p.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
