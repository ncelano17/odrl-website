"""Write the website's pages."""
import datetime as dt
import hashlib
import json
import re
import shutil
from itertools import groupby
from pathlib import Path
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from . import config
from .league import person
from .rank import RESULTS, SHARES, WEIGHTS, bubble, moves, points_races, power

ET = ZoneInfo("America/New_York")
HERE = Path(__file__).parent
DASH = "\N{EN DASH}"


def slug(tag, taken):
    """An address for a gamertag. `taken` maps addresses already used."""
    base = re.sub(r"[^a-z0-9]+", "-", tag.casefold()).strip("-") or "driver"
    s, n = base, 1
    while s in taken:
        n += 1
        s = f"{base}-{n}"
    taken[s] = tag
    return s


def day(d, weekday=False):
    return f"{d:%A, }" * weekday + f"{d:%B} {d.day}" + ("" if weekday else f", {d.year}")


def clock(t):
    return f"{t.hour % 12 or 12}:{t:%M %p}"


def num(v):
    return DASH if v is None else f"{v:,.2f}" if isinstance(v, float) else str(v)


def nth(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def titles(league, name, past=()):
    """Championships won under any of these team names, newest first: the drivers' one by one, the owners' as {series: seasons}, and older names that won any."""
    names = {person(n) for n in (name, *past)}
    owned = {}
    for c in league.champions:
        if person(c.owner) in names:
            owned.setdefault(c.series, []).append(c.season)
    drove = [c for c in reversed(league.champions) if person(c.team) in names]
    # an older name is worth a mention, a shorter spelling of today's name is not
    used = {person(n) for c in league.champions for n in (c.team, c.owner)}
    older = [n for n in past if person(n) in used and person(n) not in person(name)]
    return drove, owned, older


def retired(league):
    """Teams in the Champions Hall that no longer race, as (name, drivers' champions, {series: seasons}), most titles first."""
    racing = {person(n) for t in config.teams() for n in (t.name, *t.past)} | {"n/a", ""}
    names = {}
    for c in league.champions:
        for n in (c.team, c.owner):
            if person(n) not in racing:
                names.setdefault(person(n), n.strip())
    rows = [(n, *titles(league, n)[:2]) for n in names.values()]
    return sorted(rows, key=lambda r: (-len(r[1]) - sum(map(len, r[2].values())), r[0].casefold()))


def many(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def short(track):
    """'Nashville Superspeedway' to 'Nashville'."""
    t = track
    while (n := re.sub(r"\s+(\(.*\)|International|Motor|Speedway|Superspeedway|Raceway)$", "", t)) != t:
        t = n
    return t


def parks(s, tag):
    """How many points races this driver started and parked."""
    return sum(x.parked and person(x.tag) == person(tag) for r in points_races(s) for x in r.results)


def headline(s):
    name = config.SERIES[s.key].name
    ranked = [d for d in s.drivers if d.rank is not None and d.points]
    if not points_races(s) or not ranked:
        return f"{name} has not raced yet"
    top = [d.tag for d in ranked if d.points == ranked[0].points]
    if len(top) > 1:
        who = " and ".join([", ".join(top[:-1]), top[-1]]) if len(top) < 4 else f"{len(top)} drivers"
        return f"{who} are tied on {num(ranked[0].points)} points"
    if len(ranked) == 1:
        return f"{top[0]} leads"
    gap = ranked[0].points - ranked[1].points
    return f"{top[0]} leads by {num(gap)} {'point' if gap == 1 else 'points'}"


def subline(s):
    done = points_races(s)
    if not done:
        return "Standings appear here after the first race."
    if len(done) == 1:
        return "One points race is done."
    winners = {person(r.results[0].tag) for r in done}
    if len(winners) == 1:
        return f"{len(done)} points races are done, and {done[0].results[0].tag} has won them all."
    return f"{len(done)} points races are done, with {len(winners)} different winners."


def upcoming(series, races, now):
    out = []
    for r in races:
        if r.done or r.date is None:
            continue
        at = dt.datetime.combine(r.date, series.start, ET)
        if at + dt.timedelta(hours=3) > now:
            out.append({"track": short(r.track), "when": f"{day(at, True)}, {clock(at)} ET",
                        "starts_at": at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    return sorted(out, key=lambda x: x["starts_at"])


def schedule(league, now):
    """Every series' races as (coming up, already run), each a list of (month, rows)."""
    coming, done = [], []
    for k, s in league.series.items():
        for r in s.races:
            at = r.date and dt.datetime.combine(r.date, config.SERIES[k].start, ET)
            over = r.done or (at and at + dt.timedelta(hours=3) <= now) or (not at and r.status != "Pending")
            (done if over else coming).append({"s": config.SERIES[k], "r": r, "at": at, "next": False, "late": bool(over)})
    last = dt.datetime.max.replace(tzinfo=ET)
    coming.sort(key=lambda x: x["at"] or last)
    seen = set()
    for x in coming:
        x["next"] = x["s"].key not in seen
        seen.add(x["s"].key)
    done.sort(key=lambda x: (x["at"] is not None, x["at"] or last, x["r"].round), reverse=True)

    def months(rows, undated):
        return [(title, list(g)) for title, g in groupby(rows, lambda x: f"{x['at']:%B %Y}" if x["at"] else undated)]
    return months(coming, "Date to be announced"), months(done, "Before the season")


def _people(league):
    """Everyone with a standing, a seat or a result, keyed by person()."""
    people = {}

    def add(tag):
        return people.setdefault(person(tag), {"tag": tag, "rows": {}, "seats": {}, "races": {}})

    for key, s in league.series.items():
        for d in s.drivers:
            add(d.tag)["rows"][key] = d
        for r in s.races:
            for res in r.results:
                if res.total is None:  # a misspelled gamertag shouldn't become a driver
                    continue
                add(res.tag)["races"].setdefault(key, []).append((r, res))
    for t in league.teams:
        for seat in t.seats:
            add(seat.tag)["seats"][seat.series] = (t, seat)
    taken = {}
    for p in sorted(people.values(), key=lambda p: (person(p["tag"]), p["tag"])):
        p["slug"] = slug(p["tag"], taken)
        p["all_time"] = league.all_time(p["tag"])
    return people


def site(league, out, base, now):
    out = Path(out)
    people = _people(league)
    taken = {}
    codes = {t.code for t in league.teams}
    mains = [t for t in league.teams if t.parent not in codes]  # a team with a parent is shown on the parent's page
    team_slug = {t.code: slug(t.code, taken) for t in mains}
    team_slug.update({t.code: team_slug[t.parent] for t in league.teams if t.parent in team_slug})
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True, undefined=StrictUndefined,
                      trim_blocks=True, lstrip_blocks=True)
    env.filters.update(num=num, nth=nth, short=short, day=day, dash=lambda v: DASH if v in (None, "") else v)
    now = now.astimezone(ET)

    # browsers keep old styles for a while, so the address changes whenever a style or script does
    version = hashlib.sha256(b"".join(f.read_bytes() for f in sorted((HERE / "static").glob("*.*")))).hexdigest()[:8]

    def driver_url(tag):
        return f"{base}drivers/{people[person(tag)]['slug']}/"

    cars = {(k, person(d.tag)): d.car for k, s in league.series.items() for d in s.drivers}
    ranks = {k: [d for d in s.drivers if d.rank is not None][:10] for k, s in league.series.items() if points_races(s)}

    def car_of(key, res):
        return "" if res.is_sub or res.total is None else cars.get((key, person(res.tag)), "")

    env.globals.update(
        version=version, base=base, config=config, league=league, MINUS="\N{MINUS SIGN}", car_of=car_of, parks=parks, person=person,
        team_by={t.code: t for t in league.teams}, ticker=[(config.SERIES[k], rows) for k, rows in ranks.items() if rows], series=config.SERIES, team_slug=team_slug, many=many,
        updated=f"{day(now)}, {clock(now)} ET", known=lambda tag: person(tag) in people, driver_url=driver_url,
        series_nav=[(f"{base}{k}/", s.name, k) for k, s in config.SERIES.items()])

    def page(path, template, **data):
        f = out / path / "index.html" if not path.endswith(".html") else out / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(env.get_template(template).render(**data), encoding="utf-8")

    shutil.copytree(HERE / "static", out / "static", dirs_exist_ok=True)
    (out / ".nojekyll").touch()

    next_races = {k: upcoming(config.SERIES[k], s.races, now) for k, s in league.series.items()}
    clocks = sorted(config.SERIES.values(), key=lambda s: next_races[s.key][0]["starts_at"] if next_races[s.key] else "9")
    board = []
    for k, s in league.series.items():
        done = points_races(s)
        ranked = [d for d in s.drivers if d.rank is not None]
        board.append({"s": config.SERIES[k], "leader": ranked[0] if done and ranked else None, "last": done[-1] if done else None,
                      "owner": s.owners[0] if done and s.owners else None, "drivers": sum(d.starts > 0 for d in s.drivers)})
    page("", "home.html", nav="home", clocks=clocks, next_races=next_races, clock_json=json.dumps, board=board)

    for k, s in league.series.items():
        info, done = config.SERIES[k], points_races(s)
        lead = max((d.points for d in s.drivers), default=0)
        best = max((o.points for o in s.owners), default=0)
        page(k, "series.html", nav=k, info=info, s=s, headline=headline(s), subline=subline(s), last=done[-1] if done else None,
             next=next_races[k][0] if next_races[k] else None, lead=lead, best=best, moved=moves(s), bubble=bubble(s))
        for r in s.races:
            if r.done:
                page(f"{k}/r{r.round:02d}", "race.html", nav=k, info=info, r=r)

    for p in people.values():
        main = next((x for x in p["rows"].values() if x.car), None)
        colour = next((t.color for t, _ in p["seats"].values()), "#e5e147")
        page(f"drivers/{p['slug']}", "driver.html", nav="", p=p, main=main, colour=colour,
             average={k: league.average_finish(k, p["tag"]) for k in p["rows"]})

    coming, finished = schedule(league, now)
    page("schedule", "schedule.html", nav="schedule", coming=coming, finished=finished, clock=clock)

    page("power", "power.html", nav="power", weights=WEIGHTS, shares=SHARES, results=RESULTS,
         boards=[(config.SERIES[k], rows) for k, s in league.series.items() if (rows := power(s))])

    past = {t.code: t.past for t in config.teams()}
    cards = []
    for t in mains:
        runs = [x for x in league.teams if x.parent == t.code]
        squads, places = [], []
        for k, s in league.series.items():
            for x in [t, *runs]:
                seats = [(seat, people[person(seat.tag)]) for seat in x.seats if seat.series == k]
                if seats:
                    seats.sort(key=lambda v: -(v[1]["rows"][k].points if k in v[1]["rows"] else 0))
                    squads.append((config.SERIES[k], seats, x))
                for o in s.owners:
                    if o.team == x.code and k != "gn":
                        places.append((config.SERIES[k], o, len(s.owners), x))
        wins = sum(p["rows"][info.key].wins for info, seats, _ in squads for _, p in seats if info.key in p["rows"])
        count = len({person(seat.tag) for x in [t, *runs] for seat in x.seats})
        line = f"{many(count, 'driver')}, {many(wins, 'win') if wins else 'no wins yet'} in Season {config.SEASON}"
        also = [f"Partnered with {x.name} in {' and '.join(s.name for k, s in config.SERIES.items() if any(seat.series == k for seat in x.seats))}" for x in runs]
        cards.append((t, line, also))
        page(f"teams/{team_slug[t.code]}", "team.html", nav="teams", t=t, line=line, also=also, squads=squads, places=places,
             titles=None if t.code == "Solo" else titles(league, t.name, [n for x in [t, *runs] for n in ([] if x is t else [x.name]) + list(past.get(x.code, ()))]))
    cards.sort(key=lambda c: (c[0].code == "Solo", c[0].name.casefold()))  # solo drivers aren't a team, so they go last
    page("teams", "teams.html", nav="teams", cards=cards, retired=retired(league))

    ranked = sorted(league.wins, key=lambda w: -w.wins)
    page("history", "history.html", nav="history", wins=ranked, total=sum(w.wins for w in ranked),
         seasons=len({(c.series, c.season) for c in league.champions}))
    page("404.html", "404.html", nav="")

