"""
Every state (plus DC) with a rough take on its current standard plate, and a
spot on the tile map. Colors are approximations, not the official designs.

(code, name, caption, background, text, header, header style, tile col, tile row)
"""

STATES = [
    ("AL", "Alabama", "Sweet Home Alabama", "#f4f6fb", "#1d2d6b", "#b31b1b", "script", 6, 6),
    ("AK", "Alaska", "The Last Frontier", "#f6d23a", "#1d3c8f", "#1d3c8f", "block", 0, 0),
    ("AZ", "Arizona", "Grand Canyon State", "#f7e4c4", "#7b1e1e", "#7b1e1e", "block", 1, 5),
    ("AR", "Arkansas", "The Natural State", "#eef3f7", "#173f8a", "#b31b1b", "script", 4, 5),
    ("CA", "California", "dmv.ca.gov", "#fbfbf8", "#1c2f7a", "#c8102e", "script", 0, 4),
    ("CO", "Colorado", "", "#ffffff", "#1e5a2b", "#1e5a2b", "block", 2, 4),
    ("CT", "Connecticut", "Constitution State", "#e9eef6", "#1d3c8f", "#1d3c8f", "block", 9, 3),
    ("DE", "Delaware", "The First State", "#c9a64a", "#13284d", "#13284d", "block", 9, 4),
    ("DC", "District of Columbia", "End Taxation Without Representation", "#ffffff", "#b31b1b", "#1d3c8f", "block", 8, 5),
    ("FL", "Florida", "Sunshine State", "#ffffff", "#156b3a", "#e0721a", "script", 8, 7),
    ("GA", "Georgia", "In God We Trust", "#ffffff", "#1a1a1a", "#1d3c8f", "script", 7, 6),
    ("HI", "Hawaii", "Aloha State", "#ffffff", "#1a1a1a", "#4b2a83", "block", 0, 7),
    ("ID", "Idaho", "Famous Potatoes", "#f2f4f8", "#1d2d6b", "#1d2d6b", "block", 1, 2),
    ("IL", "Illinois", "Land of Lincoln", "#ffffff", "#1a1a1a", "#b31b1b", "script", 5, 2),
    ("IN", "Indiana", "In God We Trust", "#ffffff", "#1a1a1a", "#1d3c8f", "block", 5, 3),
    ("IA", "Iowa", "", "#ffffff", "#1d3c8f", "#1d3c8f", "block", 4, 3),
    ("KS", "Kansas", "", "#f7f3df", "#1a1a1a", "#1d3c8f", "block", 3, 5),
    ("KY", "Kentucky", "Unbridled Spirit", "#ffffff", "#1d3c8f", "#1d3c8f", "script", 5, 4),
    ("LA", "Louisiana", "Sportsman's Paradise", "#ffffff", "#1a1a1a", "#1d3c8f", "block", 4, 6),
    ("ME", "Maine", "Vacationland", "#ffffff", "#1d3c8f", "#1d3c8f", "block", 11, 0),
    ("MD", "Maryland", "", "#ffffff", "#1a1a1a", "#b31b1b", "script", 8, 4),
    ("MA", "Massachusetts", "The Spirit of America", "#ffffff", "#b31b1b", "#1d3c8f", "block", 10, 2),
    ("MI", "Michigan", "Great Lakes", "#ffffff", "#1d3c8f", "#1d3c8f", "script", 7, 2),
    ("MN", "Minnesota", "10,000 Lakes", "#eaf2fa", "#1d3c8f", "#1d3c8f", "block", 4, 2),
    ("MS", "Mississippi", "In God We Trust", "#eef3f7", "#1d3c8f", "#1d3c8f", "script", 5, 6),
    ("MO", "Missouri", "Show-Me State", "#ffffff", "#1d3c8f", "#b31b1b", "block", 4, 4),
    ("MT", "Montana", "Treasure State", "#d9e6f2", "#1d3c8f", "#1d3c8f", "block", 2, 2),
    ("NE", "Nebraska", "The Good Life", "#ffffff", "#1a1a1a", "#1d3c8f", "block", 3, 4),
    ("NV", "Nevada", "Home Means Nevada", "#d9e8f7", "#1d3c8f", "#1d3c8f", "block", 1, 3),
    ("NH", "New Hampshire", "Live Free or Die", "#eef6f0", "#13502f", "#13502f", "block", 10, 1),
    ("NJ", "New Jersey", "Garden State", "#f5f0cc", "#1a1a1a", "#1a1a1a", "block", 8, 3),
    ("NM", "New Mexico", "Land of Enchantment", "#f6d23a", "#b31b1b", "#b31b1b", "block", 2, 5),
    ("NY", "New York", "Excelsior", "#ffffff", "#1d3c8f", "#e0721a", "block", 8, 2),
    ("NC", "North Carolina", "First in Flight", "#ffffff", "#7b1e1e", "#1d3c8f", "block", 6, 5),
    ("ND", "North Dakota", "Legendary", "#f3eadb", "#1a1a1a", "#1d3c8f", "block", 3, 2),
    ("OH", "Ohio", "Birthplace of Aviation", "#ffffff", "#1d3c8f", "#b31b1b", "block", 6, 3),
    ("OK", "Oklahoma", "", "#e6f2f7", "#1d3c8f", "#1d3c8f", "block", 3, 6),
    ("OR", "Oregon", "", "#eef4ee", "#1d3c8f", "#1d3c8f", "block", 0, 3),
    ("PA", "Pennsylvania", "visitPA.com", "#ffffff", "#1d3c8f", "#1d3c8f", "block", 7, 3),
    ("RI", "Rhode Island", "Ocean State", "#ffffff", "#1d3c8f", "#1d3c8f", "block", 9, 2),
    ("SC", "South Carolina", "While I Breathe I Hope", "#ffffff", "#13284d", "#13284d", "script", 7, 5),
    ("SD", "South Dakota", "Great Faces. Great Places.", "#ffffff", "#1d3c8f", "#1d3c8f", "block", 3, 3),
    ("TN", "Tennessee", "", "#eef3f7", "#13284d", "#13284d", "block", 5, 5),
    ("TX", "Texas", "The Lone Star State", "#ffffff", "#1a1a1a", "#1a1a1a", "block", 3, 7),
    ("UT", "Utah", "Life Elevated", "#ffffff", "#1a1a1a", "#b31b1b", "block", 1, 4),
    ("VT", "Vermont", "Green Mountain State", "#13502f", "#ffffff", "#ffffff", "block", 9, 1),
    ("VA", "Virginia", "Virginia is for Lovers", "#ffffff", "#13284d", "#13284d", "script", 7, 4),
    ("WA", "Washington", "Evergreen State", "#ffffff", "#1d3c8f", "#1d3c8f", "script", 0, 2),
    ("WV", "West Virginia", "Wild and Wonderful", "#ffffff", "#13284d", "#c9a64a", "block", 6, 4),
    ("WI", "Wisconsin", "America's Dairyland", "#ffffff", "#1a1a1a", "#1d3c8f", "block", 6, 2),
    ("WY", "Wyoming", "", "#f6f1e3", "#1a1a1a", "#7b1e1e", "block", 2, 3),
]


def rows():
    for code, name, caption, bg, text, header, style, col, row in STATES:
        yield {
            "code": code,
            "name": name,
            "slug": name.lower().replace(" ", "-"),
            "caption": caption,
            "style": {"bg": bg, "text": text, "header": header, "header_style": style},
            "tile_x": col,
            "tile_y": row,
        }


# why there's nothing on file, for the states that never handed anything over
NO_RECORDS = {
    "AL": "Alabama's revenue department excludes motor vehicle records from its open records policy. "
          "Only the odd recalled plate (like S8TAN) has ever made the news.",
    "DE": "Delaware's DMV says it keeps no database of rejections, and its vanity plate program has been on hold "
          "since a 2024 court ruling.",
    "HI": "Plates are handled by the counties, and Honolulu and Hawaii County both say they keep no list of "
          "rejections.",
    "MS": "No public records release or news coverage of Mississippi's rejected plates has turned up.",
    "NM": "The MVD has answered requests with \"no responsive documents\", since its records are filed by customer, "
          "not by plate.",
    "SC": "SCDMV says it doesn't keep records of rejected applications.",
    "WV": "West Virginia's DMV says it keeps no list of denied or prohibited plates.",
    "WY": "WYDOT keeps a prohibited word list, but the only released copy is on a site we can't download from.",
}
