"""Two or three sentences on why a driver is ranked where they are, written only from the race results."""
from . import config
from .league import person
from .rank import points_races
from .words import nth, place

OPEN = 5  # how many summaries in each series show without a tap
NUMBERS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
PARTS = {"season": "season pace", "recent": "recent pace", "results": "results"}


def number(n):
    return NUMBERS[n] if n < len(NUMBERS) else str(n)


def count(n, word):
    return f"{number(n)} {word}{'' if n == 1 else 's'}"


def listed(words):
    return " and ".join(filter(None, [", ".join(words[:-1]), words[-1]]))


def _races(s, tag):
    """This driver's points races, newest first, as (track, finish, race). Instead of a finish: "parked", "sub" or None."""
    out = []
    for r in reversed(points_races(s)):
        mine = [x for x in r.results if person(x.tag) == person(tag)]
        own = next((x for x in mine if x.total is not None and not x.is_sub), None)
        how = "sub" if mine and own is None and mine[0].is_sub else None
        out.append((place(r.track), how if own is None else "parked" if own.parked else own.pos, r))
    return out


def _season(tag, ran):
    n, finishes = len(ran), [f for _, f, _ in ran]
    if n == 1:
        return f"{tag} has one full race this season, {nth(finishes[0])} at {ran[0][0]}."
    average = f"an average finish of {sum(finishes) / n:.1f}"
    wins, fives, tens = (sum(f <= k for f in finishes) for k in (1, 5, 10))
    stages = sum(person(t) == person(tag) for _, _, r in ran for _, t in r.stage_winners)
    poles = sum(person(r.pole) == person(tag) for _, _, r in ran)
    has = [count(fives, "top 5")] if fives > wins else [count(tens, "top 10")] if tens > wins else []
    has += [count(stages, "stage win")] if stages else []
    has += ["a pole" if poles == 1 else count(poles, "pole")] if poles else []
    races = f"in {count(n, 'race')}"
    if wins:
        won = list(dict.fromkeys(t for t, f, _ in reversed(ran) if f == 1))
        won = f"won at {listed(won)}" if len(won) == wins <= 3 else f"has won {number(wins)} times"
        return f"{tag} {won}{' and has ' + listed(has) if has else ''} {races}, with {average}."
    best = min(finishes)
    best = f"with a best of {nth(best)} at {next(t for t, f, _ in ran if f == best)} and {average}"
    if not tens:
        extra = f" and has {listed(has)}" if has else ""
        return f"{tag} is still looking for a first top 10 after {count(n, 'race')}{extra}, {best}."
    return f"{tag} has {listed(has)} {races}, {best}."


def _streak(finishes, fits):
    """How many finishes in a row, from the newest, fit with the one before (None for the newest)."""
    n = 0
    while n < len(finishes) and fits(finishes[n], finishes[n - 1] if n else None):
        n += 1
    return n


def _latest(races, ran):
    track, last, _ = races[0]
    away = _streak([f for _, f, _ in races], lambda f, _: not isinstance(f, int))
    if away > 1:
        what = "race of their own" if any(f == "sub" for _, f, _ in races[:away]) else "full race"
        return f"With no {what} since {ran[0][0]}, the last {number(away)} races count as zeros and pull the score down."
    if away:
        what = {"parked": "start and park", "sub": "substitute drive", None: "missed race"}[last]
        return f"The {what} at {track} is skipped, so it does not count against the score."
    if len(ran) == 1:
        return ""
    now = [f for _, f, _ in races[:_streak([f for _, f, _ in races], lambda f, _: isinstance(f, int))]]
    for most, needed in ((5, 2), (10, 3)):
        n = _streak(now, lambda f, _: f <= most)
        if n >= needed:
            latest = "a win" if last == 1 else f"{'an' if last == 8 else 'a'} {nth(last)}"
            return f"{number(n).capitalize()} straight top {most}s, the latest {latest} at {track}."
    for fits, how in ((lambda f, newer: newer is None or f > newer, "better"), (lambda f, newer: newer is None or f < newer, "worse")):
        n = _streak(now, fits)
        if n >= 3:
            return f"The last {number(n)} finishes keep getting {how}, from {nth(now[n - 1])} at {races[n - 1][0]} to {nth(last)} at {track}."
    here, (before, was, _) = f"The latest finish was {nth(last)} at {track}", races[1]
    if not isinstance(was, int):
        return f"{here}, after {dict(parked='a start and park', sub='a substitute drive').get(was, 'a missed race')} at {before}."
    step = "well up from" if was - last >= 10 else "well down from" if last - was >= 10 else "after"
    return f"{here}, {step} {nth(was)} at {before}."


def _place(s, rows, i, races):
    p, name = rows[i], config.SERIES[s.key].name
    on = [isinstance(f, int) for _, f, _ in races]
    zeros = [not here and not all(on[max(n - 1, 0):n] + on[n + 1:n + 2]) for n, here in enumerate(on)]
    if any(zeros) and all(on[:1]):
        return "Races missed back to back earlier this season still count as zeros and hold the score down."
    if not all(on) and not any(zeros) and p.points_rank - p.rank >= 5:
        return f"Missed races cost points, so {p.tag} is only {nth(p.points_rank)} in the standings."
    stands = {k: 1 + sum(getattr(q, k) > getattr(p, k) for q in rows) for k in PARTS}
    if i == 0:
        firsts = [PARTS[k] for k, n in stands.items() if n == 1]
        best = f"has the best {listed(firsts)} in {name}" if firsts else f"is near the top of {name} in every part of the score"
        gap = _gap(p, rows[1]) if len(rows) > 1 else 0
        return f"{p.tag} {best}" + (f", and leads {rows[1].tag} by {gap}." if gap else ".")
    top, low = min(stands, key=stands.get), max(stands, key=stands.get)
    if stands[low] - stands[top] >= 4 and stands[top] <= 10:
        line = f"{PARTS[top].capitalize()} {'rank' if top == 'results' else 'ranks'} {nth(stands[top])} in {name}, but {PARTS[low]} only {nth(stands[low])}"
    else:
        line = f"Season pace ranks {nth(stands['season'])} in {name} and recent pace {nth(stands['recent'])}"
    gap = _gap(rows[i - 1], p)
    return f"{line}, with a score {f'{gap} behind' if gap else 'level with'} {rows[i - 1].tag}."


def _gap(a, b):
    """The difference between two scores as the page shows them."""
    d = round(round(a.score, 1) - round(b.score, 1), 1)
    return f"{d:.1f}" if d else ""


def summaries(s, rows):
    """{tag: text} for the ranked drivers of one series."""
    out = {}
    for i, p in enumerate(rows):
        races = _races(s, p.tag)
        ran = [r for r in races if isinstance(r[1], int)]
        out[p.tag] = " ".join(filter(None, [_season(p.tag, ran), _latest(races, ran), _place(s, rows, i, races)]))
    return out
