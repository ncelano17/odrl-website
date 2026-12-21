import pytest
import make_workbook as mw
from odrl import league as lg


def fails(change, *need, ban=()):
    s, h = mw.season(), mw.history()
    change(s)
    with pytest.raises(lg.CheckError) as e:
        lg.build(s, h, {})
    for n in need:
        assert n in str(e.value)
    for b in ban:
        assert b not in str(e.value)


def test_complete_race_without_winner():
    def change(s):
        s["Premier R03"]["F8"] = None
    fails(change, "Premier R03", "winner")


def test_empty_series():
    def change(s):
        s["NXT Standings"]["B8"] = None
    fails(change, "NXT Standings")


def test_duplicate_driver():
    def change(s):
        s["Premier Standings"]["B10"] = "ace"
    fails(change, "Premier Standings", "row 10")


@pytest.mark.parametrize("name", ["Sam Quill", "pat quigley", "Pat Q"])
def test_real_name_stops_without_printing_it(name):
    def change(s):
        s["Premier Standings"]["B12"] = name
    fails(change, "Premier Standings", "row 12", ban=[name])


def test_real_name_in_race():
    def change(s):
        s["Premier R03"]["F10"] = "Sam Quill"
    fails(change, "Premier R03", ban=["Quill"])


def test_unreadable_date_names_the_tab():
    def change(s):
        s["Premier Standings"]["M12"] = "soon"
    fails(change, "Premier Standings", "date")
