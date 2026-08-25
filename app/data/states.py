"""
Every state (plus DC) with a rough take on its current standard plate, used
until a state has a real design in ui/lib/plate-styles.js. Map positions are
in tiles.py.

(code, name, caption, background, text, header, header style)
"""

STATES = [
    ("AL", "Alabama", "Sweet Home Alabama", "#f4f6fb", "#1d2d6b", "#b31b1b", "script"),
    ("AK", "Alaska", "The Last Frontier", "#f6d23a", "#1d3c8f", "#1d3c8f", "block"),
    ("AZ", "Arizona", "Grand Canyon State", "#f7e4c4", "#7b1e1e", "#7b1e1e", "block"),
    ("AR", "Arkansas", "The Natural State", "#eef3f7", "#173f8a", "#b31b1b", "script"),
    ("CA", "California", "dmv.ca.gov", "#fbfbf8", "#1c2f7a", "#c8102e", "script"),
    ("CO", "Colorado", "", "#ffffff", "#1e5a2b", "#1e5a2b", "block"),
    ("CT", "Connecticut", "Constitution State", "#e9eef6", "#1d3c8f", "#1d3c8f", "block"),
    ("DE", "Delaware", "The First State", "#c9a64a", "#13284d", "#13284d", "block"),
    ("DC", "District of Columbia", "End Taxation Without Representation", "#ffffff", "#b31b1b", "#1d3c8f", "block"),
    ("FL", "Florida", "Sunshine State", "#ffffff", "#156b3a", "#e0721a", "script"),
    ("GA", "Georgia", "In God We Trust", "#ffffff", "#1a1a1a", "#1d3c8f", "script"),
    ("HI", "Hawaii", "Aloha State", "#ffffff", "#1a1a1a", "#4b2a83", "block"),
    ("ID", "Idaho", "Famous Potatoes", "#f2f4f8", "#1d2d6b", "#1d2d6b", "block"),
    ("IL", "Illinois", "Land of Lincoln", "#ffffff", "#1a1a1a", "#b31b1b", "script"),
    ("IN", "Indiana", "In God We Trust", "#ffffff", "#1a1a1a", "#1d3c8f", "block"),
    ("IA", "Iowa", "", "#ffffff", "#1d3c8f", "#1d3c8f", "block"),
    ("KS", "Kansas", "", "#f7f3df", "#1a1a1a", "#1d3c8f", "block"),
    ("KY", "Kentucky", "Unbridled Spirit", "#ffffff", "#1d3c8f", "#1d3c8f", "script"),
    ("LA", "Louisiana", "Sportsman's Paradise", "#ffffff", "#1a1a1a", "#1d3c8f", "block"),
    ("ME", "Maine", "Vacationland", "#ffffff", "#1d3c8f", "#1d3c8f", "block"),
    ("MD", "Maryland", "", "#ffffff", "#1a1a1a", "#b31b1b", "script"),
    ("MA", "Massachusetts", "The Spirit of America", "#ffffff", "#b31b1b", "#1d3c8f", "block"),
    ("MI", "Michigan", "Great Lakes", "#ffffff", "#1d3c8f", "#1d3c8f", "script"),
    ("MN", "Minnesota", "10,000 Lakes", "#eaf2fa", "#1d3c8f", "#1d3c8f", "block"),
    ("MS", "Mississippi", "In God We Trust", "#eef3f7", "#1d3c8f", "#1d3c8f", "script"),
    ("MO", "Missouri", "Show-Me State", "#ffffff", "#1d3c8f", "#b31b1b", "block"),
    ("MT", "Montana", "Treasure State", "#d9e6f2", "#1d3c8f", "#1d3c8f", "block"),
    ("NE", "Nebraska", "The Good Life", "#ffffff", "#1a1a1a", "#1d3c8f", "block"),
    ("NV", "Nevada", "Home Means Nevada", "#d9e8f7", "#1d3c8f", "#1d3c8f", "block"),
    ("NH", "New Hampshire", "Live Free or Die", "#eef6f0", "#13502f", "#13502f", "block"),
    ("NJ", "New Jersey", "Garden State", "#f5f0cc", "#1a1a1a", "#1a1a1a", "block"),
    ("NM", "New Mexico", "Land of Enchantment", "#f6d23a", "#b31b1b", "#b31b1b", "block"),
    ("NY", "New York", "Excelsior", "#ffffff", "#1d3c8f", "#e0721a", "block"),
    ("NC", "North Carolina", "First in Flight", "#ffffff", "#7b1e1e", "#1d3c8f", "block"),
    ("ND", "North Dakota", "Legendary", "#f3eadb", "#1a1a1a", "#1d3c8f", "block"),
    ("OH", "Ohio", "Birthplace of Aviation", "#ffffff", "#1d3c8f", "#b31b1b", "block"),
    ("OK", "Oklahoma", "", "#e6f2f7", "#1d3c8f", "#1d3c8f", "block"),
    ("OR", "Oregon", "", "#eef4ee", "#1d3c8f", "#1d3c8f", "block"),
    ("PA", "Pennsylvania", "visitPA.com", "#ffffff", "#1d3c8f", "#1d3c8f", "block"),
    ("RI", "Rhode Island", "Ocean State", "#ffffff", "#1d3c8f", "#1d3c8f", "block"),
    ("SC", "South Carolina", "While I Breathe I Hope", "#ffffff", "#13284d", "#13284d", "script"),
    ("SD", "South Dakota", "Great Faces. Great Places.", "#ffffff", "#1d3c8f", "#1d3c8f", "block"),
    ("TN", "Tennessee", "", "#eef3f7", "#13284d", "#13284d", "block"),
    ("TX", "Texas", "The Lone Star State", "#ffffff", "#1a1a1a", "#1a1a1a", "block"),
    ("UT", "Utah", "Life Elevated", "#ffffff", "#1a1a1a", "#b31b1b", "block"),
    ("VT", "Vermont", "Green Mountain State", "#13502f", "#ffffff", "#ffffff", "block"),
    ("VA", "Virginia", "Virginia is for Lovers", "#ffffff", "#13284d", "#13284d", "script"),
    ("WA", "Washington", "Evergreen State", "#ffffff", "#1d3c8f", "#1d3c8f", "script"),
    ("WV", "West Virginia", "Wild and Wonderful", "#ffffff", "#13284d", "#c9a64a", "block"),
    ("WI", "Wisconsin", "America's Dairyland", "#ffffff", "#1a1a1a", "#1d3c8f", "block"),
    ("WY", "Wyoming", "", "#f6f1e3", "#1a1a1a", "#7b1e1e", "block"),
]


def rows():
    from app.data.tiles import positions
    tiles = positions()
    for code, name, caption, bg, text, header, style in STATES:
        col, row = tiles[code]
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
    "MS": "No public records release, court record or news report identifying a denied Mississippi plate has been located.",
    "WV": "The West Virginia Division of Motor Vehicles has stated that it does not maintain a list of denied or prohibited plates.",
}


# who reviews personalized plates in each state, as named on their releases
AGENCIES = {
    "AL": "Alabama Department of Revenue",
    "AK": "Alaska Division of Motor Vehicles",
    "AZ": "Arizona Motor Vehicle Division",
    "AR": "Arkansas Department of Finance and Administration",
    "CA": "California Department of Motor Vehicles",
    "CO": "Colorado Division of Motor Vehicles",
    "CT": "Connecticut Department of Motor Vehicles",
    "DE": "Delaware Division of Motor Vehicles",
    "DC": "District of Columbia Department of Motor Vehicles",
    "FL": "Florida Department of Highway Safety and Motor Vehicles",
    "GA": "Georgia Department of Revenue",
    "HI": "Hawaii county motor vehicle offices",
    "ID": "Idaho Transportation Department",
    "IL": "Illinois Secretary of State",
    "IN": "Indiana Bureau of Motor Vehicles",
    "IA": "Iowa Department of Transportation",
    "KS": "Kansas Department of Revenue",
    "KY": "Kentucky Transportation Cabinet",
    "LA": "Louisiana Office of Motor Vehicles",
    "ME": "Maine Bureau of Motor Vehicles",
    "MD": "Maryland Motor Vehicle Administration",
    "MA": "Massachusetts Registry of Motor Vehicles",
    "MI": "Michigan Department of State",
    "MN": "Minnesota Driver and Vehicle Services",
    "MS": "Mississippi Department of Revenue",
    "MO": "Missouri Department of Revenue",
    "MT": "Montana Motor Vehicle Division",
    "NE": "Nebraska Department of Motor Vehicles",
    "NV": "Nevada Department of Motor Vehicles",
    "NH": "New Hampshire Division of Motor Vehicles",
    "NJ": "New Jersey Motor Vehicle Commission",
    "NM": "New Mexico Motor Vehicle Division",
    "NY": "New York Department of Motor Vehicles",
    "NC": "North Carolina Division of Motor Vehicles",
    "ND": "North Dakota Department of Transportation",
    "OH": "Ohio Bureau of Motor Vehicles",
    "OK": "Oklahoma Tax Commission",
    "OR": "Oregon Driver and Motor Vehicle Services",
    "PA": "Pennsylvania Department of Transportation",
    "RI": "Rhode Island Division of Motor Vehicles",
    "SC": "South Carolina Department of Motor Vehicles",
    "SD": "South Dakota Division of Motor Vehicles",
    "TN": "Tennessee Department of Revenue",
    "TX": "Texas Department of Motor Vehicles",
    "UT": "Utah Division of Motor Vehicles",
    "VT": "Vermont Department of Motor Vehicles",
    "VA": "Virginia Department of Motor Vehicles",
    "WA": "Washington State Department of Licensing",
    "WV": "West Virginia Division of Motor Vehicles",
    "WI": "Wisconsin Division of Motor Vehicles",
    "WY": "Wyoming Department of Transportation",
}
