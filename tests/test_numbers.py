"""A team can have its own car number style."""
from dataclasses import replace
from pathlib import Path
import pytest
from odrl import config
from test_countdown import browser  # noqa: F401
from test_features import pages  # noqa: F401


@pytest.fixture(autouse=True)
def legion(fixed_settings, monkeypatch):
    teams = [replace(t, numbers="legion", also=()) if t.code == "ILM" else t for t in config.teams()]
    teams.append(config.TeamInfo("HLM", "HLM", ("HLM/ILM",), "High Line", "#ff8a80", "", "ILM", (), "legion"))
    monkeypatch.setattr(config, "teams", lambda: teams)


def styled(p, where):
    return [(e.inner_text(), e.locator(".legion").count() == 1) for e in p.locator(where).all()]


def test_iron_legion_numbers_everywhere_and_nobody_elses(pages):  # noqa: F811
    p = pages("premier/")
    rows = {r.locator("th a").inner_text(): r.locator(".no .legion").count() for r in p.locator(".sortable tbody tr").all() if r.locator(".no").count()}
    assert rows["Cat"] == 1 and rows["Ace"] == 0
    board = {r.locator("a").inner_text(): r.locator("b .legion").count() for r in p.locator(".pylon li").all()}
    assert board["Cat"] == 1 and board["Ace"] == 0
    assert p.evaluate("document.fonts.load('20px Legion', '09').then(f => f.length)") == 1 and not p.faults
    p.goto("http://localhost:4173/premier/r03/")
    assert p.locator("tbody tr", has_text="Cat").locator(".no .legion").count() == 1
    p.goto("http://localhost:4173/drivers/cat/")
    assert styled(p, ".carno") == [("9", True)]
    p.goto("http://localhost:4173/drivers/ace/")
    assert [s for _, s in styled(p, ".carno")] == [False]


def test_the_partner_truck_team_matches(pages):  # noqa: F811
    p = pages("teams/ilm/")
    cars = {t.locator("h2").inner_text(): t.locator("td.car .legion").count() > 0 for t in p.locator("section:has(td.car)").all()}
    assert cars == {"Premier drivers": True, "NXT drivers": True, "Trucks drivers": True}


def test_numbers_fit_a_phone(pages):  # noqa: F811
    for path in ("premier/", "power/", "teams/ilm/", "drivers/cat/"):
        assert pages(path, width=390).evaluate("document.documentElement.scrollWidth - innerWidth") <= 0


def test_every_style_in_the_team_list_has_a_look_and_a_font():
    static = Path(config.__file__).parent / "static"
    css = (static / "site.css").read_text()
    for row in config._csv("teams.csv"):
        if row["numbers"]:
            font, *colours = row["numbers"].split()
            assert f".{font}{{--face:" in css and (static / f"{font}.woff2").is_file(), row["code"]
            assert f".{colours[0]}{{--fill:" in css if colours else "--fill:" in css.split(f".{font}{{")[1].split("}")[0], row["code"]


@pytest.mark.parametrize("name", ["legion", "seven", "brush", "volt", "mission", "redline", "bolt"])
def test_digits_sit_where_they_were_drawn(name):
    """A side bearing that differs from the outline makes browsers shift each digit by a different amount."""
    ttLib = pytest.importorskip("fontTools.ttLib")
    pytest.importorskip("brotli")
    font = ttLib.TTFont(Path(config.__file__).parent / "static" / f"{name}.woff2")
    for digit in "0123456789":
        glyph = font.getBestCmap()[ord(digit)]
        assert font["hmtx"][glyph][1] == font["glyf"][glyph].xMin, digit


@pytest.mark.parametrize("name", ["seven", "brush", "volt", "mission", "redline", "bolt"])
def test_every_pair_of_digits_is_evenly_spaced(name):
    ttLib = pytest.importorskip("fontTools.ttLib")
    pytest.importorskip("brotli")
    pytest.importorskip("shapely")
    from shapely import affinity
    from shapely.geometry import Polygon
    font = ttLib.TTFont(Path(config.__file__).parent / "static" / f"{name}.woff2")
    kern = {}
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            for first, pairs in zip(sub.Coverage.glyphs, sub.PairSet):
                for pair in pairs.PairValueRecord:
                    kern[first, pair.SecondGlyph] = pair.Value1.XAdvance
    shapes = {}
    for digit in "0123456789":
        points, ends, _ = font["glyf"]["d" + digit].getCoordinates(font["glyf"])
        starts = [0] + [end + 1 for end in ends]
        shapes["d" + digit] = max((Polygon(points[a:b + 1]).buffer(0) for a, b in zip(starts, ends)), key=lambda p: p.area)
    for a in shapes:
        for b in shapes:
            step = font["hmtx"][a][0] + 60 + kern.get((a, b), 0)
            gap = shapes[a].distance(affinity.translate(shapes[b], step, 0))
            assert 94 <= gap <= 136, (a, b, round(gap))


def test_iron_legion_has_every_pair_as_one_overlapped_shape():
    ttLib = pytest.importorskip("fontTools.ttLib")
    pytest.importorskip("brotli")
    font = ttLib.TTFont(Path(config.__file__).parent / "static" / "legion.woff2")
    gsub, width = font["GSUB"].table, font["hmtx"]
    for tag in ("liga", "ss01"):
        lookups = {i for f in gsub.FeatureList.FeatureRecord if f.FeatureTag == tag for i in f.Feature.LookupListIndex}
        pairs = {}
        for i in lookups:
            for sub in gsub.LookupList.Lookup[i].SubTable:
                for first, ligatures in getattr(sub, "ExtSubTable", sub).ligatures.items():
                    pairs |= {(first, x.Component[0]): x.LigGlyph for x in ligatures}
        assert len(pairs) == 100, tag
        for (a, b), pair in pairs.items():
            assert width[pair][0] < width[a][0] + width[b][0], (tag, a, b)


def test_iron_legion_pairs_really_overlap_on_the_page(pages):  # noqa: F811
    p = pages("premier/")
    wide = """([big, n]) => document.fonts.load('100px Legion', '09').then(() => {
        const box = document.createElement('div'); box.className = big ? 'carno' : ''; box.style.cssText = 'font-size:100px;display:inline-block;padding:0';
        box.innerHTML = `<i class="num legion" style="font-size:100px">${n}</i>`; document.body.append(box);
        const w = box.firstChild.getBoundingClientRect().width; box.remove(); return w })"""
    one, small, big = (p.evaluate(wide, x) for x in ([False, "8"], [False, "88"], [True, "88"]))
    assert big < small < 2 * one
