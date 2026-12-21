import make_workbook as mw
import build
from odrl import fetch


def run(monkeypatch, tmp_path, change=lambda s: None):
    monkeypatch.setenv("ODRL_SEASON_SHEET", "S")
    monkeypatch.setenv("ODRL_HISTORY_SHEET", "H")
    s = mw.season(); change(s)
    monkeypatch.setattr(fetch, "workbook", lambda i: s if i == "S" else mw.history())
    return build.main(["--out", str(tmp_path / "site"), "--base-url", "/odrl"]), tmp_path / "site"


def test_success_prints_figures_but_no_drivers(monkeypatch, tmp_path, capsys):
    code, site = run(monkeypatch, tmp_path)
    out = capsys.readouterr().out
    assert code == 0 and (site / "index.html").exists()
    assert "Premier: 5 drivers, 2 completed races, leader on 63 points" in out and "Ace" not in out


def test_failure_leaves_no_output(monkeypatch, tmp_path, capsys):
    def change(s):
        s["NXT Standings"].title = "Oops"
    code, site = run(monkeypatch, tmp_path, change)
    assert code == 1 and not site.exists()
    assert "NXT Standings" in capsys.readouterr().out


def test_log_has_no_real_names(monkeypatch, tmp_path, capfd):
    def change(s):
        s["Premier Standings"]["B12"] = "Sam Quill"
    code, _ = run(monkeypatch, tmp_path, change)
    out = "".join(capfd.readouterr())
    assert code == 1 and "row 12" in out and "Quill" not in out


def test_unexpected_error_hides_its_message(monkeypatch, tmp_path, capfd):
    monkeypatch.setattr(build.league, "build", lambda *a: {}["Sam Quill"])
    code, site = run(monkeypatch, tmp_path)
    out = "".join(capfd.readouterr())
    assert code == 1 and "KeyError" in out and "Quill" not in out and not site.exists()
