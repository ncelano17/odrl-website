import datetime as dt
import sys
from dataclasses import replace
from pathlib import Path
import pytest
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
from odrl import config

REAL = {"SERIES": config.SERIES, "teams": config.teams}


@pytest.fixture(autouse=True)
def fixed_settings(monkeypatch):
    """Changing a real setting must never fail a test."""
    starts = {"premier": dt.time(21), "nxt": dt.time(21, 15), "trucks": dt.time(23), "gn": dt.time(21, 20)}
    monkeypatch.setattr(config, "SERIES", {k: replace(s, start=starts[k]) for k, s in config.SERIES.items()})
    monkeypatch.setattr(config, "PREVIEW", True)
    monkeypatch.setattr(config, "teams", lambda: [
        config.TeamInfo("GRM", "GRM", (), "GRM", "#bbdefb", ""), config.TeamInfo("TBR", "TBR", (), "Thunderbolt", "#cfd8dc", ""),
        config.TeamInfo("ILM", "ILM", ("HLM/ILM",), "Iron Legion Motorsports", "#ffcdd2", ""),
        config.TeamInfo("Seven One Five", "715", ("715",), "Seven One Five", "#ffe0b2", "")])


@pytest.fixture
def league():
    import make_workbook
    from odrl import league as lg
    return lg.build(make_workbook.season(), make_workbook.history(), {"Ace": "xAcex"})
