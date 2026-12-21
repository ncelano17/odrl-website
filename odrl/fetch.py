"""Download a Google Sheet as a workbook that only ever lives in memory."""
import io
import time
import urllib.request

import openpyxl


class FetchError(Exception):
    pass


def workbook(sheet_id, opener=urllib.request.urlopen):
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"
    problem = ""
    for attempt in range(3):
        if attempt:
            time.sleep(5 * attempt)
        try:
            with opener(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
                data = r.read()
        except Exception as e:  # the message can hold the sheet's address, so only its kind is kept
            problem = f"{type(e).__name__} {getattr(e, 'code', '')}".strip()
            continue
        if not data.startswith(b"PK"):
            raise FetchError("A Google Sheet did not download. It is probably not shared as 'Anyone with the link'.")
        return openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    raise FetchError(f"Google Sheets could not be reached after 3 tries ({problem}).")
