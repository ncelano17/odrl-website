"""Places gained since the last race, and power rankings. Both are worked out from the race results."""
from dataclasses import dataclass

from .league import person

WEIGHTS = (5, 4, 3, 2, 1)  # power rankings: the newest race counts five times, the one before it four times, ...


@dataclass
class Power:
    rank: int
    tag: str
    team: str
    car: str
    score: float
    move: int | str | None  # places gained, "new", or None when there is no earlier race
    finishes: list  # newest first, None for a missed race
    points_rank: int


def points_races(s):
    return [r for r in s.races if r.done and r.kind == "race"]


def _scored(race):
    """Substitutes score for the owner only, so they are left out, as in the sheet."""
    return [x for x in race.results if x.total is not None and not x.is_sub]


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


def _power_order(s, races):
    got = [{person(x.tag): x for x in _scored(r)} for r in races[::-1]]
    rows = []
    started = {k for r in races for k in (person(x.tag) for x in _scored(r))}
    for d in s.drivers:
        k = person(d.tag)
        if d.rank is not None and k in started:
            there = [k in g for g in got]
            # one missed race is skipped, two or more in a row count as zero
            counts = [here or not all(there[max(i - 1, 0):i] + there[i + 1:i + 2]) for i, here in enumerate(there)]
            used = [(w, g[k].total if k in g else 0) for w, g, c in zip(WEIGHTS, got, counts) if c]
            rows.append((sum(w * v for w, v in used) / sum(w for w, _ in used), d,
                         [g[k].pos if k in g else None for g in got[:len(WEIGHTS)]]))
    rows.sort(key=lambda r: (-r[0], r[1].rank))
    return rows


def power(s):
    races = points_races(s)
    if not races:
        return []
    before = {person(d.tag): n for n, (_, d, _) in enumerate(_power_order(s, races[:-1]), 1)} if len(races) > 1 else None
    return [Power(n, d.tag, d.team, d.car, score, None if before is None else before[person(d.tag)] - n if person(d.tag) in before else "new",
                  finishes, d.rank) for n, (score, d, finishes) in enumerate(_power_order(s, races), 1)]
