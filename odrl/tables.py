"""Find tables by their column names, so the sheet's layout can move around."""
import re


class LayoutError(Exception):
    """Safe to print: names a tab, row or column, never a value from the sheet."""


ERRORS = {"#REF!", "#N/A", "#VALUE!", "#DIV/0!", "#NAME?", "#NULL!", "#NUM!", "#ERROR!"}


def tab(wb, name):
    for ws in wb.worksheets:
        if ws.title.strip().casefold() == name.casefold():
            return ws
    raise LayoutError(f"The tab '{name}' is missing. Was it renamed?")


def _text(v):
    return re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else v


def value(cell):
    v = _text(cell.value)
    if v == "":
        return None
    if v in ERRORS:
        raise LayoutError(f"{cell.parent.title.strip()}, row {cell.row}, shows a spreadsheet error such as #REF!.")
    if isinstance(v, (int, float)) and not isinstance(v, bool) and re.fullmatch(r"0{2,}", cell.number_format or ""):
        return str(int(v)).zfill(len(cell.number_format))
    if isinstance(v, float) and v == int(v):  # Google writes 24 as 24.0
        return int(v)
    return v


def _same(v, header):
    return isinstance(v, str) and _text(v).casefold() == header.casefold()


def _find(ws, headers, first_row, last_row, key, within):
    best_missing = headers
    for row in ws.iter_rows(min_row=first_row, max_row=last_row):
        where = {h: [c.column for c in row if _same(c.value, h)] for h in headers}
        missing = [h for h in headers if not where[h]]
        if len(missing) < len(best_missing):
            best_missing = missing
        if missing:
            continue
        if within:  # the key comes first and the rest sit close by, so a neighbouring table can't be mixed in
            starts = [k for k in where[key] if all(any(k <= c <= k + within for c in where[h]) for h in headers)]
            if not starts:
                raise LayoutError(f"The tab '{ws.title.strip()}', row {row[0].row}, has moved or renamed columns around '{key}'.")
            return row[0].row, {h: next(c for c in where[h] if starts[0] <= c <= starts[0] + within) for h in headers}
        # the same header can appear in two tables on one row: take the tightest set
        sets = [{h: min(where[h], key=lambda c: abs(c - start)) for h in headers} for start in where[headers[0]]]
        # and prefer one that starts at the first header, as people read them left to right
        return row[0].row, min(sets, key=lambda s: (min(s.values()) < s[headers[0]], max(s.values()) - min(s.values())))
    raise LayoutError(f"The tab '{ws.title.strip()}' has no column named {', '.join(repr(m) for m in best_missing)}. Was it renamed?")


def read(ws, headers, key, after=1, until=None, within=None):
    """Rows as dicts, plus 'row'. Stops at the first blank key, or skips blanks up to row `until`.
    `within` limits how many columns right of the key the others may be."""
    top, cols = _find(ws, headers, after, until - 1 if until else None, key, within)
    out = []
    for n in range(top + 1, (until or ws.max_row + 1)):
        rec = {h: value(ws.cell(n, c)) for h, c in cols.items()}
        if rec[key] is None:
            if until:
                continue
            _no_gap(ws, cols, key, n)
            break
        rec["row"] = n
        out.append(rec)
    return out


def _no_gap(ws, cols, key, blank):
    """A blank in the middle would quietly drop everything below it."""
    others = [c for h, c in cols.items() if h != key]
    for n in range(blank + 1, ws.max_row + 1):
        if value(ws.cell(n, cols[key])) is not None and sum(value(ws.cell(n, c)) is not None for c in others) * 2 >= len(others):
            raise LayoutError(f"{ws.title.strip()}, row {blank}, has a blank '{key}' in the middle of the table.")


def label(ws, text):
    """The value in the cell just right of a label."""
    for row in ws.iter_rows(max_row=8):
        for c in row:
            if _same(c.value, text):
                return value(ws.cell(c.row, c.column + 1)) or ""
    raise LayoutError(f"The tab '{ws.title.strip()}' has no label '{text}'. Was it renamed?")


def heading_rows(ws, headings):
    found = {}
    for row in ws.iter_rows(max_col=1):
        for h in headings:
            if _same(row[0].value, h):
                found.setdefault(h, row[0].row)
    for h in headings:
        if h not in found:
            raise LayoutError(f"The tab '{ws.title.strip()}' has no heading '{h}'. Was it renamed?")
    return found


def pairs_under(ws, headings, left, right):
    """Tables side by side that repeat the same two headers: finds each one by the heading above it."""
    for row in ws.iter_rows(min_row=2):
        at = [c.column for c in row if _same(c.value, left)]
        if not at:
            continue
        n = row[0].row
        out = {h: (c, c + 1) for h in headings for c in at if _same(ws.cell(n - 1, c).value, h) and _same(ws.cell(n, c + 1).value, right)}
        if missing := [h for h in headings if h not in out]:
            raise LayoutError(f"The tab '{ws.title.strip()}' has no '{left}' and '{right}' columns under {', '.join(repr(m) for m in missing)}. Were they renamed?")
        return n, out
    raise LayoutError(f"The tab '{ws.title.strip()}' has no column named '{left}'. Was it renamed?")
