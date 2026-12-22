"""Places gained since the last race, the playoff bubble, and power rankings."""
from dataclasses import dataclass

from . import config
from .league import person

# power rankings
SHARES = (40, 40, 20)  # how much of the score comes from season pace, recent pace, and results
WEIGHTS = (5, 4, 3, 2, 1)  # recent pace: the newest race counts five times, the one before it four times, ...
STAGE_BONUS = .2  # stage points count this much extra
RESULTS = {"win": 5, "top 5": 2, "top 10": 1, "stage win": 1, "pole": 1}  # a win is also a top 5 and a top 10


@dataclass
class Power:
    rank: int
    tag: str
    team: str
    car: str
    score: float
    move: int | str | None  # places gained, "new", or None when there is no earlier race
    finishes: list  # newest first, None for a missed race, "parked" for a start and park
    points_rank: int
    season: float  # average points a race, stage bonus included
    recent: float  # the same over the last few races, newest counting most
    results: float  # average RESULTS a race
    stage: float = 0  # average stage points per race driven, not part of the score


def points_races(s):
    return [r for r in s.races if r.done and r.kind == "race"]


def _scored(race):
    """Substitutes score for the owner only, so they are left out, as in the sheet."""
    return [x for x in race.results if x.total is not None and not x.is_sub]


def _stages(x):
    return (x.stage1 or 0) + (x.stage2 or 0)


def stage_points(s):
    """person: stage points this season."""
    t = {}
    for x in (x for r in points_races(s) for x in _scored(r)):
        t[person(x.tag)] = t.get(person(x.tag), 0) + _stages(x)
    return t


def _table(races, penalties):
    """person: [points, wins, top 5s, top 10s], the order the sheet ranks drivers by."""
    t = {}
    for r in races:
        for x in _scored(r):
            row = t.setdefault(person(x.tag), [0, 0, 0, 0])
            for i, v in enumerate((x.total, x.pos == 1, x.pos <= 5, x.pos <= 10)):
                row[i] += v
    for p in penalties:
        if person(p.who) in t:
            t[person(p.who)][0] -= p.points
    return t


def adds_up(s):
    """Whether the race results give the sheet's points. They stop doing so when the playoffs reset points."""
    t = _table(points_races(s), s.penalties)
    return all(abs(t.get(person(d.tag), [0])[0] - d.points) < .005 for d in s.drivers if d.rank is not None)


def moves(s):
    """person: places gained in the last race (negative for lost), or "new". Empty when it can't be known."""
    races = points_races(s)
    if len(races) < 2 or not adds_up(s):
        return {}
    now = {person(d.tag): d.rank for d in s.drivers if d.rank is not None}
    # Premier's schedule starts with the duels, so a penalty may name the schedule round or the points race number
    latest = (races[-1].round, len(races))
    t = _table(races[:-1], [p for p in s.penalties if p.round not in latest])
    before = sorted((k for k in t if k in now), key=lambda k: ([-v for v in t[k]], now[k]))
    return {k: before.index(k) + 1 - n if k in t else "new" for k, n in now.items()}


@dataclass
class Bubble:
    track: str  # where the last race before the playoffs is run
    left: int  # races still to go before the playoffs
    inside: list  # (driver, points ahead of the first driver outside)
    outside: list  # (driver, points behind the last driver inside, or None if they can't start enough races)


def bubble(s):
    """Who is in the playoffs right now. None for a series without playoffs, and once the playoffs are on."""
    every = [r for r in s.races if r.kind == "race"]
    left = config.PLAYOFF_RACES - len(points_races(s))
    ranked = [d for d in s.drivers if d.rank is not None]
    if not config.SERIES[s.key].has_stages or not points_races(s) or left < 0 or len(every) < config.PLAYOFF_RACES or not adds_up(s):
        return None
    able = [d for d in ranked if d.starts + left >= config.PLAYOFF_STARTS]  # the others' place passes down (rule 4.3.1)
    inside, chasing = able[:config.PLAYOFF_DRIVERS], able[config.PLAYOFF_DRIVERS:]
    if not chasing:
        return None
    return Bubble(every[config.PLAYOFF_RACES - 1].track, left, [(d, d.points - chasing[0].points) for d in inside],
                  [(d, inside[-1].points - d.points if d in chasing else None) for d in ranked if d not in inside])


def _mean(pairs):
    return sum(w * v for w, v in pairs) / sum(w for w, _ in pairs)


def _pace(x):
    return x.total + STAGE_BONUS * _stages(x)


def _results(race, x):
    k = person(x.tag)
    return (RESULTS["win"] * (x.pos == 1) + RESULTS["top 5"] * (x.pos <= 5) + RESULTS["top 10"] * (x.pos <= 10)
            + RESULTS["stage win"] * sum(person(tag) == k for _, tag in race.stage_winners) + RESULTS["pole"] * (person(race.pole) == k))


def _power_order(s, races):
    races = races[::-1]
    entered = [{person(x.tag): x for x in _scored(r)} for r in races]
    got = [{k: x for k, x in e.items() if not x.parked} for e in entered]  # a start and park is treated as a missed race
    rows = []
    started = {k for g in got for k in g}
    for d in s.drivers:
        k = person(d.tag)
        if d.rank is not None and k in started:
            there = [k in g for g in got]
            # one missed race is skipped, two or more in a row count as zero
            counts = [here or not all(there[max(i - 1, 0):i] + there[i + 1:i + 2]) for i, here in enumerate(there)]
            pace = [(1, _pace(g[k]) if k in g else 0) for g, c in zip(got, counts) if c]
            newest = [(w, _pace(g[k]) if k in g else 0) for w, g, c in zip(WEIGHTS, got, counts) if c]
            results = [(1, _results(r, g[k]) if k in g else 0) for r, g, c in zip(races, got, counts) if c]
            rows.append((d, (_mean(pace), _mean(newest), _mean(results)),
                         [g[k].pos if k in g else "parked" if k in e else None for g, e in zip(got[:len(WEIGHTS)], entered)]))
    # each part is measured against the best driver in the series, so the score is out of 100
    best = [max(parts) or 1 for parts in zip(*(p for _, p, _ in rows))]
    rows = [(round(sum(share * p / b for share, p, b in zip(SHARES, parts, best)), 6), d, parts, finishes) for d, parts, finishes in rows]
    rows.sort(key=lambda r: (-r[0], r[1].rank))
    return rows


def power(s):
    races = points_races(s)
    if not races:
        return []
    before = {person(d.tag): n for n, (_, d, _, _) in enumerate(_power_order(s, races[:-1]), 1)} if len(races) > 1 else None
    earned = {}
    for x in (x for r in races for x in _scored(r) if not x.parked):
        earned.setdefault(person(x.tag), []).append((1, _stages(x)))
    return [Power(n, d.tag, d.team, d.car, score, None if before is None else before[person(d.tag)] - n if person(d.tag) in before else "new",
                  finishes, d.rank, *parts, _mean(earned[person(d.tag)])) for n, (score, d, parts, finishes) in enumerate(_power_order(s, races), 1)]
