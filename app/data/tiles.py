"""
Where each state sits on the tile map. Every cell is three characters wide,
so this reads like the map itself. Move a code around and restart.
The arrange mode on /states?arrange spits out a new grid to paste here.
"""

GRID = """
AK                               ME
                              VT NH
WA ID MT ND MN WI MI       NY MA
OR NV WY SD IA IL IN OH PA NJ CT RI
CA UT CO NE MO KY WV VA MD DE
   AZ NM KS AR TN NC SC DC
         OK LA MS AL GA
HI       TX                FL
"""


def positions(grid=GRID):
    out = {}
    for y, line in enumerate(grid.strip("\n").splitlines()):
        for x in range(0, len(line), 3):
            code = line[x:x + 2].strip()
            if code:
                out[code] = (x // 3, y)
    return out
