import pytest
import make_workbook as mw
from odrl import league as lg, tables


def fails(change, *need, ban=(), hist=False):
    s, h = mw.season(), mw.history()
    change(h if hist else s)
    with pytest.raises((lg.CheckError, tables.LayoutError)) as e:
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


def set_all(ws, old, new):
    for row in ws.iter_rows():
        for c in row:
            if c.value == old:
                c.value = new
                return


# the name guard must never switch itself off
@pytest.mark.parametrize("tab,old", [("Team Rosters ", "Driver's Name"), ("Team Rosters ", "Driver's Gamertag"), ("Drivers", "Driver name"), ("Drivers", "Gamertag")])
def test_renamed_name_column_stops(tab, old):
    fails(lambda s: set_all(s[tab], old, "Changed"), tab.strip())


def test_renamed_drivers_tab_stops():
    def change(s):
        s["Drivers"].title = "People"
    fails(change, "Drivers")


def test_renamed_history_name_stops():
    fails(lambda h: set_all(h["All Time Wins List"], "Name", "Person"), "All Time Wins List", hist=True)


@pytest.mark.parametrize("tab,cell", [("Premier Owner Standings", "A8"), ("Team Rosters ", "C9"), ("Premier R03", "J8"),
                                      ("Premier Owner Standings", "H8"), ("Premier Standings", "L10")])
def test_real_name_in_any_shown_field_stops(tab, cell):
    def change(s):
        assert s[tab][cell].value
        s[tab][cell] = "Sam Quill"
    fails(change, ban=["Quill"])


def test_real_name_in_champions_stops():
    def change(h):
        h["Champions Hall"]["F3"] = "Pat Quigley"
    fails(change, ban=["Quigley"], hist=True)


# damaged cells
@pytest.mark.parametrize("cell", ["L10", "B10", "B9", "A9"])
def test_blank_in_the_middle(cell):
    def change(s):
        s["Premier Standings"][cell] = None
    if cell == "A9":  # a blank rank alone is normal
        s = mw.season(); change(s); lg.build(s, mw.history(), {})
    else:
        fails(change, "Premier Standings", "row " + cell[1:])


def test_blank_first_rank_in_history():
    def change(h):
        h["All Time Wins List"]["B3"] = None
    fails(change, "All Time Wins List", "row 3", hist=True)


@pytest.mark.parametrize("cell", ["B10", "D10"])
def test_spreadsheet_errors_stop(cell):
    def change(s):
        s["Premier Standings"][cell] = "#REF!"
    fails(change, "Premier Standings", "row 10")


@pytest.mark.parametrize("cell", ["G9", "H9", "A9"])
def test_finisher_with_missing_figures_stops(cell):
    def change(s):
        s["Premier R03"][cell] = None
    fails(change, "Premier R03", "row 9")


def test_blank_owner_standings_stop():
    def change(s):
        s["NXT Owner Standings"]["A8"] = None
    fails(change, "NXT Owner Standings")


# renamed columns must not match a neighbouring table
def test_renamed_roster_column_stops():
    fails(lambda s: set_all(s["Team Rosters "], "Car #", "Number"), "Team Rosters", "Car #")


def test_renamed_owner_columns_stop():
    fails(lambda s: set_all(s["Premier Owner Standings"], "Owner", "Team"), "Premier Owner Standings")
    def second(s):
        s["Premier Owner Standings"]["H7"] = "Team"
    fails(second, "Premier Owner Standings")


def test_missing_pole_label_stops():
    fails(lambda s: set_all(s["Premier R03"], "Pole sitter", "Pole"), "Premier R03", "Pole sitter")
