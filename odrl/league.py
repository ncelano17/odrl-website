"""Turn the two workbooks into plain data, and refuse to if something looks wrong."""
import datetime as dt
import re
from dataclasses import dataclass, field, fields, is_dataclass

from . import config, tables


class CheckError(Exception):
    """Safe to print: never holds a value from the sheet, only where to look."""


@dataclass
class Driver:
    rank: int | None
    tag: str
    team: str
    car: str
    make: str
    starts: int
    points: float
    wins: int
    top5: int
    top10: int
    playoff_points: int | None = None
    stage_wins: int | None = None


@dataclass
class Owner:
    rank: int | None
    name: str
    team: str
    starts: int
    points: float
    wins: int


@dataclass
class Penalty:
    who: str
    round: int | None
    points: float | None


@dataclass
class Result:
    pos: int
    tag: str
    team: str
    race_points: float | None  # both None when the sheet hasn't matched the gamertag
    total: float | None
    stage1: int | None = None
    stage2: int | None = None
    is_sub: bool = False
    parked: bool = False  # Entry type "Start and Park"


@dataclass
class Race:
    series: str
    round: int
    track: str
    date: dt.date | None
    laps: int | None
    status: str
    kind: str
    pole: str = ""
    fastest_lap: str = ""
    results: list = field(default_factory=list)
    stage_winners: list = field(default_factory=list)

    @property
    def done(self):
        return self.status == "Complete"


@dataclass
class SeriesData:
    key: str
    drivers: list
    owners: list
    races: list
    penalties: list


@dataclass
class Seat:
    series: str
    tag: str
    car: str
    make: str
    kind: str  # driver, affiliate or substitute


@dataclass
class Team:
    code: str
    plate: str
    name: str
    color: str
    logo: str
    seats: list
    parent: str = ""
    numbers: str = ""


@dataclass
class Win:
    tag: str
    wins: int
    by_series: dict


@dataclass
class Champion:
    series: str
    season: str
    driver: str
    owner: str
    team: str = ""


WIN_COLUMNS = ["Premier", "NXT", "Hybrid", "Xfinity", "Trucks", "Grand National"]


def person(tag):
    """One driver can be typed 'SMOKINkilla' in one series and 'SmokinKilla' in another."""
    return re.sub(r"\s+", "", tag).casefold()


@dataclass
class League:
    series: dict
    teams: list
    wins: list
    champions: list
    matches: dict
    licenses: dict
    warnings: list = field(default_factory=list)

    def all_time(self, tag):
        name = self.matches.get(person(tag))
        return max((w.wins for w in self.wins if name and person(w.tag) == name), default=None)

    def grade(self, tag):
        """This driver's license, the same in every series."""
        return self.licenses.get(person(tag))

    def average_finish(self, series, tag):
        got = [r.pos for race in self.series[series].races if race.kind == "race"
               for r in race.results if person(r.tag) == person(tag)]
        return sum(got) / len(got) if got else None


def _num(v, where):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise CheckError(f"{where} should be a number.") from None
    return int(f) if f == int(f) else round(f, 4)


def _date(v, where):
    if v is None:
        return None
    if str(v).casefold() in ("tbd", "tba"):
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    try:
        return dt.datetime.strptime(str(v), "%m/%d/%Y").date()
    except ValueError:
        raise CheckError(f"{where} is not a date like 12/21/2026.") from None


class _Names:
    """Real names from the sheets, kept in memory only to make sure none is shown."""

    def __init__(self, season, history):
        # one pair of columns per series, or the check would quietly miss people
        pairs = [*self._pairs(tables.tab(season, "Team Rosters"), "Driver's Name", "Driver's Gamertag", len(config.SERIES)),
                 *self._pairs(tables.tab(season, "Drivers"), "Driver name", "Gamertag", len(config.SERIES)),
                 *self._pairs(tables.tab(history, "All Time Wins List"), "Name", "Gamertag", 1)]
        same = {self.norm(n) for n, t in pairs if self.norm(n) == self.norm(t)}
        self.banned = {self.norm(n) for n, _ in pairs if " " in self.norm(n)} - same

    @staticmethod
    def norm(v):
        return re.sub(r"\s+", " ", re.sub(r"[.,]", " ", str(v or ""))).strip().casefold()

    @classmethod
    def _pairs(cls, ws, name, tag, expected):
        """Every name under a `name` header, with the gamertag on its row."""
        cols, out, found = {}, [], 0
        for row in ws.iter_rows():
            text = {c.column: cls.norm(c.value) for c in row if isinstance(c.value, str)}
            names = [c for c, v in text.items() if v == name.casefold()]
            tags = [c for c, v in text.items() if v == tag.casefold()]
            # the gamertag must be right beside the name: other tables on the row can repeat the header
            near = {n: min(tags, key=lambda t: abs(t - n)) for n in names if any(abs(t - n) == 1 for t in tags)}
            if near:
                cols = near
                found += len(near)
                continue
            for n, t in cols.items():
                out.append((ws.cell(row[0].row, n).value, ws.cell(row[0].row, t).value))
        if found != expected:
            raise CheckError(f"The tab '{ws.title.strip()}' should have {expected} '{name}' and '{tag}' column pairs. "
                             "Without them, real names can't be kept off the site.")
        return out

    def check(self, tag, where):
        if self.norm(tag) in self.banned:
            raise CheckError(f"{where} has a driver's real name where a gamertag belongs.")
        return self.shown.get(person(str(tag)), str(tag))

    def sweep(self, value, where):
        """A last look at everything about to be shown."""
        if isinstance(value, str):
            if self.norm(value) in self.banned:
                raise CheckError(f"A driver's real name was about to be shown ({where}).")
        elif is_dataclass(value):
            for f in fields(value):
                self.sweep(getattr(value, f.name), f"{where}, {type(value).__name__} {f.name}")
        elif isinstance(value, dict):
            for k, v in value.items():
                self.sweep(v, f"{where} {k}" if isinstance(k, str) and k in config.SERIES else where)
        elif isinstance(value, (list, tuple)):
            for v in value:
                self.sweep(v, where)


def _teams():
    infos = config.teams()
    return infos, {person(a): t.code for t in infos for a in (t.code, *t.also)}


def _owner_name(series, raw, codes):
    """Grand National 'owners' are makes, written like 'Name(Ford)'."""
    raw = str(raw or "")
    if series.key == "gn":
        m = re.search(r"\((.+?)\)", raw)
        return m.group(1).strip() if m else raw
    return codes.get(person(raw), raw)


def _rosters(wb, names, codes):
    ws = tables.tab(wb, "Team Rosters")
    heads = {k: f"{s.name} Series" for k, s in config.SERIES.items()}
    rows = tables.heading_rows(ws, list(heads.values()))
    cols = ["Driver's Gamertag", "Driver's Owner", "Affiliation", "Car #", "Manufacturer"]
    out = {}
    for key, h in heads.items():
        end = min([r for r in rows.values() if r > rows[h]], default=ws.max_row + 1)
        seats = {}
        for r in tables.read(ws, cols, cols[0], after=rows[h], until=end):
            tag = names.check(r[cols[0]], f"Team Rosters, row {r['row']}")
            car = "" if r["Car #"] is None else str(r["Car #"])
            sub = car.casefold() == "sub"
            kind = "substitute" if sub else "affiliate" if r["Affiliation"] == "Affiliated" else "driver"
            seats.setdefault(person(tag), (_owner_name(config.SERIES[key], r["Driver's Owner"], codes),
                                           Seat(key, tag, "" if sub else car, r["Manufacturer"] or "", kind)))
        out[key] = seats
    return out


def _licenses(wb, names, warnings):
    """person: grade. The tab lists drivers under each series, but a driver has one license, so any of them will do."""
    ws = tables.tab(wb, "Licenses")
    top, cols = tables.pairs_under(ws, [s.name for s in config.SERIES.values()], "Driver Gamertag", "License")
    out = {}
    for s in config.SERIES.values():
        for n in range(top + 1, ws.max_row + 1):
            tag, grade = (tables.value(ws.cell(n, c)) for c in cols[s.name])
            if tag is None or grade is None:
                continue
            grade = str(grade).upper()
            if grade not in config.LICENSES:
                warnings.append(f"Licenses, row {n}: a {s.name} license is not A, B, C or D, so it isn't shown.")
                continue
            who = person(str(tag))
            if out.setdefault(person(names.shown.get(who, who)), grade) != grade:
                warnings.append(f"Licenses, row {n}: a {s.name} license differs from the one this driver has in an earlier series, which is the one shown.")
    return out


def _kind(track):
    t = track.casefold()
    return "qualifier" if "qualifier" in t else "duel" if "duel" in t else "race"


def _read_results(wb, series, race, names, codes, warnings):
    tab = f"{series.tab_prefix} R{race.round:02d}"
    ws = tables.tab(wb, tab)
    pos = "Position" if series.has_stages else "Finish"
    cols = [pos, "Race Results", "Race pts", "Total pts", "Entry status", "Team", "Entry type", "Sub team"]
    cols += ["Stage 1 Results", "Stage 1 pts", "Stage 2 Results", "Stage 2 pts"] if series.has_stages else ["Fastest lap driver"]
    for r in tables.read(ws, cols, "Race Results", until=ws.max_row + 1):
        flagged = str(r["Entry status"] or "").casefold() == "check roster entry"
        if flagged and r[pos] is not None and r["Total pts"] is None:
            if r[pos] == 1:
                raise CheckError(f"{tab}, row {r['row']}: the winner is marked 'Check roster entry'. Fix the gamertag there.")
            warnings.append(f"{tab}, row {r['row']}: the sheet says 'Check roster entry', so this finish has no points.")
        elif None in (r[pos], r["Race pts"], r["Total pts"]):
            raise CheckError(f"{tab}, row {r['row']}, has a finisher with a blank position or points.")
    rows = tables.read(ws, cols, pos, until=ws.max_row + 1)
    stage = [{}, {}]
    if series.has_stages:
        for n in (1, 2):
            for r in rows:
                if r[f"Stage {n} Results"] is not None:
                    tag = names.check(r[f"Stage {n} Results"], f"{tab}, row {r['row']}")
                    stage[n - 1][person(tag)] = (tag, _num(r[f"Stage {n} pts"], f"{tab}, row {r['row']}, Stage {n} pts"))
        race.stage_winners = [(n, next(iter(s.values()))[0]) for n, s in enumerate(stage, 1) if s]
        race.pole = names.check(tables.label(ws, "Pole sitter"), f"{tab}, Pole sitter")
        race.fastest_lap = names.check(tables.label(ws, "Fastest lap"), f"{tab}, Fastest lap")
    else:
        race.fastest_lap = next((names.check(r["Fastest lap driver"], f"{tab}, row {r['row']}") for r in rows if r["Fastest lap driver"]), "")
    for r in rows:
        if r["Race Results"] is None:
            continue
        at = f"{tab}, row {r['row']}"
        tag = names.check(r["Race Results"], at)
        sub = r["Entry type"] == "Sub"
        race.results.append(Result(
            _num(r[pos], f"{at}, {pos}"), tag, _owner_name(series, r["Sub team"] if sub else r["Team"], codes),
            _num(r["Race pts"], f"{at}, Race pts"), _num(r["Total pts"], f"{at}, Total pts"),
            *(s.get(person(tag), (None, None))[1] or None for s in stage), sub,
            str(r["Entry type"] or "").strip().casefold() == "start and park"))
    if not race.results or race.results[0].pos != 1:
        raise CheckError(f"{tab} is marked Complete but has no winner in position 1.")


def _series(wb, series, seats, names, codes, warnings):
    tab = f"{series.name} Standings"
    ws = tables.tab(wb, tab)
    cols = ["Rank", "Driver", "Starts", "Points", "Wins", "Top 5s", "Top 10s"]
    if series.has_stages:
        cols += ["Playoff Points", "Stage Wins"]
    drivers, seen = [], set()
    for r in tables.read(ws, cols, "Driver"):
        at = f"{tab}, row {r['row']}"
        tag = names.check(r["Driver"], at)
        if person(tag) in seen:
            raise CheckError(f"{at} repeats a driver who is already in the standings.")
        seen.add(person(tag))
        n = {c: _num(r[c], f"{at}, {c}") for c in cols if c != "Driver"}
        team, seat = seats.get(person(tag), ("", None))
        drivers.append(Driver(n["Rank"], tag, team, seat.car if seat else "", seat.make if seat else "",
                              n["Starts"] or 0, n["Points"] or 0, n["Wins"] or 0, n["Top 5s"] or 0, n["Top 10s"] or 0,
                              n.get("Playoff Points"), n.get("Stage Wins")))
    races = []
    blank = None
    for r in tables.read(ws, ["Round", "Track", "Date", "Laps", "Race status"], "Round"):
        at = f"{tab}, row {r['row']}"
        status = str(r["Race status"] or "Pending")
        status = {"complete": "Complete", "completed": "Complete", "pending": "Pending"}.get(status.casefold(), status)
        if r["Track"] is None:
            if status == "Complete":
                raise CheckError(f"{at} is a completed race with no track.")
            blank = blank or at
            continue
        if blank:
            raise CheckError(f"{blank} has a blank Track in the middle of the schedule.")
        race = Race(series.key, _num(r["Round"], f"{at}, Round"), str(r["Track"]), _date(r["Date"], f"{at}, the race date"),
                    _num(r["Laps"], f"{at}, Laps"), status, _kind(str(r["Track"])))
        if race.done:
            _read_results(wb, series, race, names, codes, warnings)
        races.append(race)
    if not drivers and any(r.done for r in races):
        raise CheckError(f"{tab} has completed races but no drivers.")

    otab = f"{series.name} Owner Standings"
    ows = tables.tab(wb, otab)
    owners = []
    for r in tables.read(ows, ["Owner", "Rank", "Starts", "Points", "Wins"], "Owner", within=7):
        if person(str(r["Owner"])) == "promoted":  # where the sheet moves drivers who left for a higher series; not an owner
            continue
        at = f"{otab}, row {r['row']}"
        code = _owner_name(series, names.check(r["Owner"], at), codes)
        owners.append(Owner(_num(r["Rank"], f"{at}, Rank"), code if series.key == "gn" else str(r["Owner"]), code,
                            _num(r["Starts"], f"{at}, Starts") or 0, _num(r["Points"], f"{at}, Points") or 0, _num(r["Wins"], f"{at}, Wins") or 0))
    owners.sort(key=lambda o: (o.rank is None, o.rank or 0))
    if not owners and any(r.done for r in races):
        raise CheckError(f"{otab} is empty although races are complete.")
    pens = []
    for sheet, t, who in ((ws, tab, "Driver"), (ows, otab, "Owner")):
        for r in tables.read(sheet, [who, "Round", "Points Deducted"], who, within=3):
            at = f"{t}, penalties, row {r['row']}"
            name = names.check(r[who], at) if who == "Driver" else _owner_name(series, r[who], codes)
            points = _num(r["Points Deducted"], f"{at}, Points Deducted")
            if points:  # some rows name a driver but take nothing away
                pens.append(Penalty(name, _num(r["Round"], f"{at}, Round"), points))
    return SeriesData(series.key, drivers, owners, races, pens)


def _history(wb, names):
    ws = tables.tab(wb, "All Time Wins List")
    wins, seen = [], set()
    for r in tables.read(ws, ["Rank", "Gamertag", "All Time Wins", *WIN_COLUMNS], "Rank"):
        if r["Gamertag"] is None:
            continue
        at = f"All Time Wins List, row {r['row']}"
        w = Win(names.check(r["Gamertag"], at), _num(r["All Time Wins"], f"{at}, All Time Wins") or 0,
                {c: _num(r[c], f"{at}, {c}") or 0 for c in WIN_COLUMNS})
        if (person(w.tag), w.wins) not in seen:
            seen.add((person(w.tag), w.wins))
            wins.append(w)
    champs = []
    for r in tables.read(tables.tab(wb, "Champions Hall"), ["Series", "Season", "Drivers Champion", "Drivers Team", "Owners Champion"], "Series"):
        if r["Drivers Champion"] is not None:
            at = f"Champions Hall, row {r['row']}"
            champs.append(Champion(str(r["Series"]), str(r["Season"] or ""), names.check(r["Drivers Champion"], at), str(r["Owners Champion"] or ""),
                                   str(r["Drivers Team"] or "")))
    return wins, champs


def build(season, history, matches, shown=None):
    names = _Names(season, history)
    names.shown = {person(a): b for a, b in (shown or {}).items()}
    infos, codes = _teams()
    seats = _rosters(season, names, codes)
    warnings = []
    series = {k: _series(season, s, seats[k], names, codes, warnings) for k, s in config.SERIES.items()}
    order = {t.code: t for t in infos}
    grouped = {}
    for key in seats:
        if key != "gn":
            for code, seat in seats[key].values():
                if code:
                    grouped.setdefault(code, []).append(seat)
    teams = []
    for code in [*order, *(c for c in grouped if c not in order)]:
        if code in grouped:
            t = order.get(code)
            teams.append(Team(code, t.plate if t else code, t.name if t else code, t.color if t else "#c4c4c4", t.logo if t else "", grouped[code], t.parent if t else "", t.numbers if t else ""))
    wins, champions = _history(history, names)
    league = League(series, teams, wins, champions, {person(names.shown.get(person(a), a)): person(b) for a, b in matches.items()},
                    _licenses(season, names, warnings), warnings)
    names.sweep(league, "checking")
    return league
