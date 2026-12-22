"""Settings the league may want to change."""
import csv
import datetime as dt
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEASON = 14
PREVIEW = True  # shows a "Preview" banner and asks search engines to stay away
PLAYOFF_RACES = 10  # points races before the playoffs begin (rule 4.1)
PLAYOFF_DRIVERS = 10  # how many drivers make them, on points only (rule 4.3)
PLAYOFF_STARTS = 6  # races a driver must start to be allowed in (rule 5.2)
LICENSES = {  # what each grade allows, as the Licenses tab puts it
    "A": "Premier-level driver, and can substitute there",
    "B": "Can substitute in Premier and Trucks",
    "C": "Can substitute in NXT",
    "D": "Rookie level, and can substitute in Trucks only",
}
JOIN_LINK = "https://discord.gg/U7ySnvaTZS"

# The sheets hold real names, so their addresses are never written in this
# public repository. They come from the repository's Actions secrets.
SEASON_SHEET_ENV = "ODRL_SEASON_SHEET"
HISTORY_SHEET_ENV = "ODRL_HISTORY_SHEET"


@dataclass(frozen=True)
class Series:
    key: str
    name: str
    tab_prefix: str
    start: dt.time  # qualifying, Eastern (rule 2.1)
    night: str
    has_stages: bool
    logo: str
    logo_alt: str


SERIES = {s.key: s for s in [
    Series("premier", "Premier", "Premier", dt.time(21, 0), "Monday", True, "premier.webp", "ODRL Premier"),
    Series("nxt", "NXT", "NXT", dt.time(21, 15), "Sunday", True, "nxt.webp", "ODRL NXT"),
    Series("trucks", "Trucks", "Trucks", dt.time(23, 0), "Saturday", True, "trucks.webp", "ODRL Truck Series"),
    Series("gn", "Grand National", "Grand National", dt.time(21, 20), "Saturday", False, "league.webp", "Over Drive Racing League"),
]}


@dataclass(frozen=True)
class TeamInfo:
    code: str
    plate: str
    also: tuple
    name: str
    color: str
    logo: str
    parent: str = ""  # the code of the team that runs this one
    past: tuple = ()  # other names the Champions Hall uses for this team
    numbers: str = ""  # the classes in site.css that draw this team's car numbers, if it has its own style


def _csv(name):
    with open(ROOT / "data" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def teams():
    return [TeamInfo(r["code"], r["plate"], tuple(a for a in r["also"].split("|") if a), r["name"], r["color"], r["logo"], r.get("parent") or "",
                     tuple(a for a in (r.get("past") or "").split("|") if a), r.get("numbers") or "")
            for r in _csv("teams.csv")]


def name_matches():
    return {r["season_gamertag"]: r["all_time_gamertag"] for r in _csv("names.csv") if r["all_time_gamertag"]}


def shown_names():
    """Gamertags the site should spell differently from the sheet."""
    return {r["season_gamertag"]: r["show_as"] for r in _csv("names.csv") if r.get("show_as")}


def sheet_id(env):
    """Accepts the bare ID or the whole link."""
    value = os.environ.get(env, "").strip()
    if "/d/" in value:
        value = value.split("/d/")[1].split("/")[0]
    if not value:
        raise SystemExit(f"The secret {env} is not set. See README, 'First-time setup'.")
    return value
