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
    assert r.stage_winners == [(1, "Ace"), (2, "[SMS]Bolt")]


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


def variant(change):
    s = mw.season(); change(s)
    return lg.build(s, mw.history(), {})


def test_status_wording():
    def change(s):
        s["Premier Standings"]["S11"] = "completed "
    assert variant(change).series["premier"].races[2].results


def test_tbd_date():
    def change(s):
        s["Premier Standings"]["M12"] = "TBD"
    assert variant(change).series["premier"].races[3].date is None


def test_only_stage_two_scored():
    def change(s):
        s["Premier R03"]["B8"] = s["Premier R03"]["B9"] = None
    assert variant(change).series["premier"].races[2].stage_winners == [(2, "[SMS]Bolt")]


def test_owners_are_in_rank_order():
    def change(s):
        s["Premier Owner Standings"]["B8"], s["Premier Owner Standings"]["B9"] = 2, 1
    assert [o.team for o in variant(change).series["premier"].owners] == ["ILM", "GRM"]


def test_whole_numbers_written_as_decimals():
    """Google writes 24 as 24.0 in its Excel files."""
    def change(s):
        s["Team Rosters "]["F10"] = 24.0
        s["Team Rosters "]["C10"] = 715.0
    lgx = variant(change)
    assert lgx.series["premier"].drivers[1].car == "24" and lgx.series["premier"].drivers[1].team == "Seven One Five"


def flagged(s):
    ws = s["Premier R03"]
    ws["F10"], ws["G10"], ws["H10"], ws["I10"], ws["M10"] = "Gusst", None, None, "Check roster entry", "Regular"


def test_row_the_sheet_flags_is_shown_without_points():
    lgx = variant(flagged)
    x = lgx.series["premier"].races[2].results[2]
    assert (x.pos, x.tag, x.total, x.race_points) == (3, "Gusst", None, None)
    assert lgx.warnings == ["Premier R03, row 10: the sheet says 'Check roster entry', so this finish has no points."]


def test_blank_points_on_a_scored_row_still_stop():
    def change(s):
        flagged(s)
        s["Premier R03"]["I10"] = "Scored"
    import pytest
    with pytest.raises(lg.CheckError, match="Premier R03, row 10"):
        variant(change)


def test_shown_name_replaces_the_sheet_name_everywhere(tmp_path):
    import datetime as dt
    from odrl import render
    lgx = lg.build(mw.season(), mw.history(), {"[SMS]Bolt": "xAcex"}, {"[sms]bolt": "Bolt"})
    assert lgx.series["premier"].races[2].stage_winners[1] == (2, "Bolt")
    assert lgx.all_time("Bolt") is not None
    render.site(lgx, tmp_path, "/", dt.datetime(2026, 12, 21, 20, tzinfo=dt.timezone.utc))
    assert (tmp_path / "drivers/bolt/index.html").exists()
    assert not any("[SMS]Bolt" in p.read_text() for p in tmp_path.rglob("*.html"))


def test_promoted_is_not_shown_as_an_owner():
    def change(s):
        ws = s["Grand National Owner Standings"]
        row = next(n for n in range(8, 60) if ws.cell(n, 1).value is None)
        for c, v in enumerate(["Promoted", None, 0, 0, 0, 0], 1):
            ws.cell(row, c).value = v
    assert "Promoted" not in [o.name for o in variant(change).series["gn"].owners]
