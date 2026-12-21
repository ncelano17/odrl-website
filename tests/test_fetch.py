import datetime as dt
import io
import pytest
import make_workbook
from odrl import config, fetch


def reply(data):
    return lambda req, timeout: io.BytesIO(data)


def test_real_settings_are_usable():
    from conftest import REAL
    assert all(isinstance(s.start, dt.time) for s in REAL["SERIES"].values())
    logos = config.ROOT / "odrl/static/logos"
    for t in REAL["teams"]():
        assert t.color.startswith("#") and len(t.color) == 7, f"{t.code}: the color should look like #bbdefb"
        assert not t.logo or (logos / t.logo).exists(), f"{t.code}: {t.logo} is not in odrl/static/logos"
    assert config.name_matches()


def test_reads_workbook():
    buf = io.BytesIO()
    make_workbook.season().save(buf)
    assert "Team Rosters " in fetch.workbook("x", reply(buf.getvalue())).sheetnames


def test_login_page_is_an_error():
    with pytest.raises(fetch.FetchError, match="not shared"):
        fetch.workbook("x", reply(b"<!doctype html><title>Sign in</title>"))


def test_network_error_never_shows_sheet_id(monkeypatch):
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    def boom(req, timeout):
        raise OSError("failed https://docs.google.com/spreadsheets/d/SECRETID/")
    with pytest.raises(fetch.FetchError) as e:
        fetch.workbook("SECRETID", boom)
    assert "SECRETID" not in str(e.value)


def test_sheet_id_from_link(monkeypatch):
    monkeypatch.setenv("T", "https://docs.google.com/spreadsheets/d/abc-1/edit?gid=0")
    assert config.sheet_id("T") == "abc-1"
