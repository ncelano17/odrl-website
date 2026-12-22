"""How places and tracks are written."""
import re


def nth(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def short(track):
    """'Nashville Superspeedway' to 'Nashville'."""
    t = track
    while (n := re.sub(r"\s+(\(.*\)|International|Motor|Speedway|Superspeedway|Raceway)$", "", t)) != t:
        t = n
    return t


def place(track):
    """How people say a track in a sentence."""
    t = short(track)
    return {"Circuit of the Americas": "COTA", "Lime Rock Park": "Lime Rock", "Lucas Oil Indianapolis Raceway Park": "Indianapolis"}.get(t, t)
