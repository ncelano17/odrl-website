import sys
from pathlib import Path
import pytest
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]


@pytest.fixture
def league():
    import make_workbook
    from odrl import league as lg
    return lg.build(make_workbook.season(), make_workbook.history(), {"Ace": "xAcex"})
