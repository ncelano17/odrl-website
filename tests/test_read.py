import datetime as dt
import make_workbook as mw
from odrl import league as lg


def test_standings_match_sheet(league):
    d = league.series["premier"].drivers
    assert [(x.rank, x.tag, x.points) for x in d] == [(1, "Ace", 63), (2, "[SMS]Bolt", 43), (3, "Cat", 30), (None, "Dot", 0), (None, "Nick Z", 0)]


def test_team_and_car_come_from_rosters(league):
    d = league.series["premier"].drivers
    assert (d[0].car, d[0].team, d[0].make) == ("07", "GRM", "Ford")
    assert d[1].car == "24" and d[3].car == ""


def test_pending_race_has_no_results(league):
    r = league.series["premier"].races[3]
    assert r.results == [] and r.status == "Pending" and r.date == dt.date(2026, 12, 21)
    assert "Leaked" not in repr(league)


def test_race(league):
    r = league.series["premier"].races[2]
    assert r.date == dt.date(2026, 12, 7) and (r.pole, r.fastest_lap) == ("Ace", "Cat")
    a, b, g, c = r.results
    assert (a.pos, a.tag, a.stage1, a.stage2, a.race_points, a.total) == (1, "Ace", 10, 8, 45, 63)
    assert b.total == 99  # kept as written, though the parts add up to 46
    assert g.is_sub and g.team == "ILM"
    assert (c.stage1, c.stage2) == (9, None)
    assert r.stage_winners == ["Ace", "[SMS]Bolt"]


def test_kinds(league):
    assert [r.kind for r in league.series["premier"].races] == ["qualifier", "duel", "race", "race"]


def test_grand_national(league):
    s = league.series["gn"]
    r = s.races[0]
    assert r.stage_winners == [] and r.pole == "" and r.fastest_lap == "ace"
    assert s.drivers[0].stage_wins is None and s.drivers[0].team == "Ford"
    assert s.owners[0].name == "Ford" and r.results[1].team == ""


def test_penalties_have_no_reason(league):
    p = league.series["premier"].penalties
    assert [(x.who, x.round, x.points) for x in p] == [("Ace", 1, 10), ("ILM", 1, 10)]
    assert "secretreason" not in repr(league)


def test_teams(league):
    by = {t.code: t for t in league.teams}
    assert [(s.series, s.tag, s.kind) for s in by["ILM"].seats] == [("premier", "Cat", "affiliate"), ("premier", "Dot", "substitute"), ("nxt", "Ace", "driver"), ("trucks", "Cat", "driver")]
    assert by["New Team"].name == "New Team" and by["New Team"].color
    assert "Ford" not in by and "TBR" not in by


def test_owner_code_joins_team(league):
    assert league.series["trucks"].owners[0].team == "ILM" and league.series["trucks"].owners[0].name == "HLM/ILM"


def test_history(league):
    assert [(w.tag, w.wins) for w in league.wins] == [("xAcex", 12), ("Catty1", 3)]
    assert "TAGPERSON" not in repr(league) and "QUIGLEY" not in repr(league)
    assert len(league.champions) == 1


def test_all_time_needs_confirmed_match(league):
    assert league.all_time("ace") == 12 and league.all_time("Cat") is None


def test_average_finish_ignores_duels(league):
    assert league.average_finish("premier", "Cat") == 4.0
