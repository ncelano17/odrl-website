import openpyxl
import pytest
import make_workbook as mw
from odrl import tables


@pytest.fixture
def ws():
    return mw.season()["Premier Standings"]


def test_two_tables_side_by_side(ws):
    assert [r["Driver"] for r in tables.read(ws, ["Rank", "Driver", "Points"], key="Driver")] == ["Ace", "[SMS]Bolt", "Cat", "Dot", "Nick Z"]
    assert len(tables.read(ws, ["Round", "Track", "Race status"], key="Round")) == 5


def test_same_header_twice_picks_the_closest_set():
    ws = mw.season()["Premier Owner Standings"]
    assert tables.read(ws, ["Owner", "Points"], key="Owner")[0]["Owner"] == "GRM"
    assert tables.read(ws, ["Owner", "Round", "Points Deducted"], key="Owner")[0]["Owner"] == "ILM"


def test_columns_can_move():
    ws = openpyxl.Workbook().active
    mw.put(ws, 12, 4, ["points ", "New", "DRIVER"])
    mw.put(ws, 13, 4, [5, "x", "Ace"])
    assert tables.read(ws, ["Driver", "Points"], key="Driver")[0]["Points"] == 5


def test_missing_column_names_tab_and_column(ws):
    with pytest.raises(tables.LayoutError) as e:
        tables.read(ws, ["Rank", "Driver", "Speed"], key="Driver")
    assert "Premier Standings" in str(e.value) and "Speed" in str(e.value)


def test_missing_tab():
    with pytest.raises(tables.LayoutError, match="Nope"):
        tables.tab(mw.season(), "Nope")


def test_label():
    ws = mw.season()["Premier R03"]
    assert tables.label(ws, "Race status") == "Complete"
    assert tables.label(ws, "Pole sitter") == "Ace"
    with pytest.raises(tables.LayoutError, match="Pole sitter"):
        tables.label(mw.season()["Trucks Standings"], "Pole sitter")


def test_leading_zeros_from_number_format():
    ws = openpyxl.Workbook().active
    mw.put(ws, 1, 1, ["Car #"])
    ws.cell(2, 1, 7).number_format = "00"
    assert tables.read(ws, ["Car #"], key="Car #")[0]["Car #"] == "07"
