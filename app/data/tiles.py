"""
Where each state sits on the tile map. Every cell is three characters wide,
so this reads like the map itself. Move a code around and restart.
The arrange mode on /states?arrange spits out a new grid to paste here.
"""
import re

GRID = """
AK                               ME
                              VT NH
WA ID MT ND MN WI MI       NY MA RI
OR NV WY SD IA IL IN OH PA NJ CT
CA UT CO NE MO KY WV VA MD DE
   AZ NM KS AR TN NC SC DC
         OK LA MS AL GA
HI       TX             FL
"""


def positions(grid=GRID):
    """{code: (col, row)}. Codes are found wherever they start, so a space or two off doesn't lose a state."""
    out, taken = {}, {}
    for y, line in enumerate(grid.strip("\n").splitlines()):
        for m in re.finditer(r"[A-Z]{2}", line):
            code, cell = m.group(), (m.start() // 3, y)
            if cell in taken:
                raise ValueError(f"tile map: {code} and {taken[cell]} both sit at column {cell[0]}, row {cell[1]}")
            out[code] = taken[cell] = cell
    return out
