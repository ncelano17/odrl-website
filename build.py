"""Download the league sheets and write the website. Prints no names, because the log is public."""
import argparse
import datetime as dt
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

from odrl import config, fetch, league, rank, render, tables


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="site")
    ap.add_argument("--base-url", default="/")
    a = ap.parse_args(argv)
    out = Path(a.out)
    shutil.rmtree(out, ignore_errors=True)
    try:
        season = fetch.workbook(config.sheet_id(config.SEASON_SHEET_ENV))
        history = fetch.workbook(config.sheet_id(config.HISTORY_SHEET_ENV))
        data = league.build(season, history, config.name_matches(), config.shown_names())
        with tempfile.TemporaryDirectory() as tmp:
            render.site(data, Path(tmp) / "site", a.base_url.rstrip("/") + "/", dt.datetime.now(dt.timezone.utc))
            shutil.copytree(Path(tmp) / "site", out)
    except (fetch.FetchError, tables.LayoutError, league.CheckError) as e:
        print(f"::error::Not updated, the last good site stays up. {e}")
        return 1
    except Exception as e:  # its message could quote the sheet, so only say where it happened
        at = traceback.extract_tb(e.__traceback__)[-1]
        print(f"::error::Not updated, the last good site stays up. {type(e).__name__} in {Path(at.filename).name} line {at.lineno}")
        return 1
    for w in data.warnings:
        print(f"::warning::{w}")
    for k, s in data.series.items():
        if not rank.adds_up(s):
            print(f"::warning::{config.SERIES[k].name}: race results do not add up to the standings, so no move arrows are shown.")
        top = max((d.points for d in s.drivers), default=0)
        print(f"{config.SERIES[k].name}: {len(s.drivers)} drivers, {sum(r.done for r in s.races)} completed races, "
              f"leader on {top} points, {sum(d.points for d in s.drivers)} points in all")
    print(f"History: {len(data.wins)} winners, {len(data.champions)} champions. Teams: {len(data.teams)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
