"""Find tables by their column names, so the sheet's layout can move around."""
import re


class LayoutError(Exception):
    pass


def tab(wb, name):
    for ws in wb.worksheets:
        if ws.title.strip().casefold() == name.casefold():
            return ws
    raise LayoutError(f"The tab '{name}' is missing. Was it renamed?")


def _text(v):
    return re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else v


def _value(cell):
    v = _text(cell.value)
    if v == "":
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool) and re.fullmatch(r"0{2,}", cell.number_format or ""):
        return str(int(v)).zfill(len(cell.number_format))
    return v


def _same(v, header):
    return isinstance(v, str) and _text(v).casefold() == header.casefold()


def _find(ws, headers, first_row):
    best_missing = headers
    for row in ws.iter_rows(min_row=first_row):
        where = {h: [c.column for c in row if _same(c.value, h)] for h in headers}
        missing = [h for h in headers if not where[h]]
        if len(missing) < len(best_missing):
            best_missing = missing
        if missing:
            continue
        # the same header can appear in two tables on one row: take the tightest set
        sets = [{h: min(where[h], key=lambda c: abs(c - start)) for h in headers} for start in where[headers[0]]]
        # and prefer one that starts at the first header, as people read them left to right
        return row[0].row, min(sets, key=lambda s: (min(s.values()) < s[headers[0]], max(s.values()) - min(s.values())))
    raise LayoutError(f"The tab '{ws.title.strip()}' has no column named {', '.join(repr(m) for m in best_missing)}. Was it renamed?")


def read(ws, headers, key, after=1, until=None):
    """Rows as dicts, plus 'row'. Stops at the first blank key, or skips blanks up to row `until`."""
    top, cols = _find(ws, headers, after)
    out = []
    for n in range(top + 1, (until or ws.max_row + 1)):
        rec = {h: _value(ws.cell(n, c)) for h, c in cols.items()}
        if rec[key] is None:
            if until:
                continue
            break
        rec["row"] = n
        out.append(rec)
    return out


def label(ws, text):
    """The value in the cell just right of a label."""
    for row in ws.iter_rows(max_row=8):
        for c in row:
            if _same(c.value, text):
                return _value(ws.cell(c.row, c.column + 1)) or ""
    return ""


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
