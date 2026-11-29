// Real plate designs, one entry per era. Each one is a blank plate image
// plus where and how the characters go on it, measured off real plates.
//
//   image   blank plate, 2:1, corners cut out
//   font    css family of the dies (see app.css)
//   ink     character colour
//   cy      middle of the characters, as a fraction of the height
//   cap     character height, as a fraction of the height
//   width   widest the characters may run, as a fraction of the width
//   edge    colour of the aluminium edge in 3d
//   finish  how the face catches light: paint (enamel on steel), sheeting
//           (reflective film, a little glitter) or flat (printed, no emboss)
//   from/to years the design was issued (to: null = still current)
//   raised  boxes [x0, y0, x1, y1] (fractions) where the ink-coloured art is stamped up too, like
//           a die-struck slogan. painted plates have all of it stamped, so they don't need this

import { plateEra } from "./era.svelte.js"

const img = import.meta.glob("../assets/plates/*/*.webp", { eager: true, import: "default" })
const at = (code, file) => img[`../assets/plates/${code}/${file}.webp`]

// the dies for these symbols sit on the keys the dmv uses for them
const CA_SYMBOLS = { "✋": "#", "♥": "$", "★": "&", "✚": "+" }
const ca = (slug, name, from, to, extra) => ({
    slug, name, from, to, image: at("CA", slug), font: "Plate CA", width: 0.86, symbols: CA_SYMBOLS, ...extra,
})

// stamped dies vs printed serials. cap is the cap height in em, advance the width of a character
export const FONT_METRICS = {
    "Plate CA": { cap: 0.998, advance: 0.52 },
    "Plate US": { cap: 0.8, advance: 0.44 },
    "Plate Flat": { cap: 0.7, advance: 0.48 },
}
export const FONT_FAMILIES = Object.keys(FONT_METRICS)

const era = (code, slug, name, from, to, extra) => ({
    slug, name, from, to, image: at(code, slug), font: "Plate US", width: 0.86, finish: "sheeting", ...extra,
})

export const STYLES = {
    AL: [era("AL", "2020", "Sunrise beach", 2020, null, { ink: "#151515", cy: 0.535, cap: 0.46, width: 0.88, edge: "#e9dfb4", font: "Plate Flat", finish: "flat" })],
    AR: [
        era("AR", "1996", "The Natural State", 1996, 2005, { ink: "#c8102e", cy: 0.59, cap: 0.45, width: 0.88, edge: "#d7d7d7" }),
        era("AR", "2006", "Diamond", 2006, null, { ink: "#151515", cy: 0.58, cap: 0.46, cx: 0.51, width: 0.9, edge: "#d9d9d9" }),
    ],
    AZ: [
        era("AZ", "1980", "Maroon", 1980, 1995, { ink: "#f2f2f2", cy: 0.5, cap: 0.48, cx: 0.51, width: 0.86, edge: "#88202a", finish: "paint" }),
        era("AZ", "1996", "Desert sunset", 1996, 2007, { ink: "#2d6b7a", cy: 0.5, cap: 0.47, cx: 0.54, width: 0.76, edge: "#e6dcc0", finish: "flat" }),
        era("AZ", "2008", "Desert sunset", 2008, null, { ink: "#22302e", cy: 0.489, cap: 0.47, cx: 0.545, width: 0.8, edge: "#dcd8cc", font: "Plate Flat", finish: "flat" }),
    ],
    CA: [
        ca("1963", "Black and gold", 1963, 1968, { ink: "#e3ad1b", cy: 0.612, cap: 0.46, edge: "#202020", finish: "paint" }),
        ca("1969", "Blue and gold", 1969, 1981, { ink: "#f2cf1c", cy: 0.617, cap: 0.47, edge: "#1d58c4", finish: "paint" }),
        ca("1982", "The Golden State", 1982, 1986, { ink: "#1c2766", cy: 0.603, cap: 0.44, edge: "#dad4c4", finish: "sheeting" }),
        ca("1987", "Red script, sticker boxes", 1987, 1992, { ink: "#1d2a76", cy: 0.625, cap: 0.47, edge: "#d9d9d9", finish: "sheeting" }),
        ca("1993", "Red script", 1993, 2010, { ink: "#1f2a64", cy: 0.615, cap: 0.45, edge: "#e6e6e6", finish: "sheeting" }),
        ca("2011", "Red script, dmv.ca.gov", 2011, null, { ink: "#22305f", cy: 0.6, cap: 0.45, edge: "#e2e2e2", finish: "sheeting" }),
    ],
    CO: [
        era("CO", "1982", "Green mountains on white", 1982, 1999, { ink: "#f1f1ec", cy: 0.475, cap: 0.44, edge: "#1d6b5c", finish: "paint" }),
        era("CO", "2000", "White mountains on green", 2000, null, { ink: "#0f3d2f", cy: 0.525, cap: 0.44, edge: "#d7dde0" }),
    ],
    CT: [
        era("CT", "1987", "Constitution State", 1987, 1999, { ink: "#f2f2ee", cy: 0.51, cap: 0.44, width: 0.86, edge: "#2a3c9c", finish: "paint" }),
        era("CT", "2000", "Sky gradient", 2000, null, { ink: "#1f2c72", cy: 0.49, cap: 0.42, width: 0.8, edge: "#d0d6de" }),
    ],
    DC: [
        era("DC", "1997", "Celebrate & Discover", 1997, 1999, { ink: "#2233b8", cy: 0.5, cap: 0.47, width: 0.86, edge: "#d4d2d2" }),
        era("DC", "2000", "Taxation (embossed)", 2000, 2000, { ink: "#1b2a86", cy: 0.495, cap: 0.48, width: 0.88, edge: "#d8dde2" }),
        era("DC", "2001", "Taxation", 2001, 2001, { ink: "#28348f", cy: 0.51, cap: 0.48, width: 0.88, edge: "#dcdce4", font: "Plate Flat", finish: "flat" }),
        era("DC", "2002", "Taxation Without Representation", 2002, 2002, { ink: "#1e2f9d", cy: 0.515, cap: 0.46, width: 0.9 }),
        era("DC", "2002-2", "washingtondc.gov", 2002, 2012, { ink: "#1c2f8c", cy: 0.495, cap: 0.47, width: 0.88, edge: "#d6d6d6", font: "Plate Flat", finish: "flat" }),
        era("DC", "2013", "District of Columbia", 2013, 2016, { ink: "#1e2f9d", cy: 0.5, cap: 0.45, width: 0.9 }),
        era("DC", "2017", "End Taxation Without Representation", 2017, 2017, { ink: "#1e2f9d", cy: 0.525, cap: 0.44, width: 0.9 }),
        era("DC", "2018", "dc.gov", 2018, null, { ink: "#3b4fd6", cy: 0.505, cap: 0.45, width: 0.88, edge: "#dcdcdc", font: "Plate Flat", finish: "flat" }),
    ],
    FL: [
        era("FL", "1997", "Orange", 1997, 2002, { raised: [[0.17, 0.76, 0.83, 0.95]], ink: "#1f6b3a", cy: 0.52, cap: 0.49, width: 0.87, edge: "#d9d3d1" }),
        era("FL", "2003", "Orange Blossom", 2003, 2024, { raised: [[0.17, 0.76, 0.83, 0.95]], ink: "#1f6b3a", cy: 0.525, cap: 0.47, cx: 0.505, width: 0.875, edge: "#d8d8da" }),
        era("FL", "2025", "America 250", 2025, null, { ink: "#1d2d6b", cy: 0.523, cap: 0.463, cx: 0.497, width: 0.89, edge: "#dccbb3" }),
    ],
    GA: [
        era("GA", "2012", "Peach State", 2012, 2025, { ink: "#2e2e33", cy: 0.525, cap: 0.44, cx: 0.52, width: 0.82, edge: "#e9e2d2" }),
        era("GA", "2026", "250th Anniversary", 2026, null, { ink: "#2a2a2e", cy: 0.505, cap: 0.46, cx: 0.615, width: 0.7, edge: "#e6e2da", font: "Plate Flat", finish: "flat" }),
    ],
    IA: [era("IA", "1985", "White on Blue", 1985, 1997, { ink: "#f2f2f2", cy: 0.52, cap: 0.46, width: 0.9, edge: "#3b548b", finish: "paint" })],
    ID: [
        era("ID", "1991", "Scenic Idaho", 1991, 1997, { ink: "#141a3c", cy: 0.495, cap: 0.45, cx: 0.47, width: 0.78, edge: "#d8d4d0" }),
        era("ID", "2008", "Scenic Idaho", 2008, null, { ink: "#151515", cy: 0.495, cap: 0.43, width: 0.82, edge: "#e4e4e8", font: "Plate Flat", finish: "flat" }),
    ],
    IN: [
        era("IN", "2008", "Torch and Stars", 2008, 2012, { ink: "#ffffff", cy: 0.515, cap: 0.42, cx: 0.615, width: 0.64, edge: "#233366", font: "Plate Flat" }),
        era("IN", "2013", "Bicentennial", 2013, 2017, { ink: "#111111", cy: 0.47, cap: 0.38, cx: 0.635, width: 0.62, edge: "#f4f4f4", font: "Plate Flat" }),
    ],
    KS: [
        era("KS", "1994", "Wheat", 1994, 2001, { ink: "#1d2d6b", cy: 0.59, cap: 0.46, cx: 0.48, width: 0.85, edge: "#d6d6d8" }),
        era("KS", "2024", "To the Stars", 2024, null, { ink: "#141414", cy: 0.55, cap: 0.44, cx: 0.575, width: 0.72, edge: "#e9d7a6", font: "Plate Flat", finish: "flat" }),
    ],
    MA: [
        era("MA", "1977", "Green on white", 1977, 1986, { ink: "#1f9c8a", cy: 0.567, cap: 0.515, cx: 0.496, width: 0.875, edge: "#dcdcdc" }),
        era("MA", "1987", "Spirit of America", 1987, null, { ink: "#c8202f", cy: 0.53, cap: 0.46, width: 0.9, edge: "#dcdcdc" }),
    ],
    MD: [
        era("MD", "1986", "Flag Shield", 1986, 2003, { ink: "#151515", cy: 0.53, cap: 0.44, width: 0.88, edge: "#969696" }),
        era("MD", "2004", "maryland.gov", 2004, 2010, { ink: "#151515", cy: 0.535, cap: 0.44, width: 0.88, edge: "#e7e7e7" }),
    ],
    ME: [era("ME", "2025", "Vacationland", 2025, null, { ink: "#1d2d6b", cy: 0.5, cap: 0.44, width: 0.84, edge: "#ebecec" })],
    MI: [
        era("MI", "1983", "Great Lakes", 1983, 2003, { ink: "#eeeeee", cy: 0.47, cap: 0.52, cx: 0.49, width: 0.87, edge: "#214997", finish: "paint" }),
        era("MI", "2004", "Great Lakes 7-character", 2004, 2006, { ink: "#eeeeee", cy: 0.49, cap: 0.48, cx: 0.51, width: 0.89, edge: "#1a4793", finish: "paint" }),
        era("MI", "2007", "michigan.gov", 2007, 2012, { ink: "#173a60", cy: 0.545, cap: 0.46, width: 0.9 }),
        era("MI", "2013", "Pure Michigan", 2013, 2020, { ink: "#1430c0", cy: 0.515, cap: 0.43, width: 0.88 }),
        era("MI", "2021", "Water-Winter Wonderland", 2021, 2023, { ink: "#f7d630", cy: 0.43, cap: 0.41, width: 0.86, edge: "#2c3d63" }),
        era("MI", "2024", "Water Wonderland (green)", 2024, null, { ink: "#ededed", cy: 0.44, cap: 0.42, cx: 0.502, width: 0.85, edge: "#0f4a44" }),
    ],
    MO: [
        era("MO", "1979", "White on Maroon", 1979, 1996, { ink: "#ffffff", cy: 0.505, cap: 0.5, width: 0.89, edge: "#8a3a38", finish: "paint" }),
        era("MO", "1997", "Gradient", 1997, 2007, { ink: "#1d2d6b", cy: 0.51, cap: 0.5, width: 0.91, edge: "#d4d8da" }),
        era("MO", "2008", "Bluebird", 2008, 2018, { ink: "#1d2d6b", cy: 0.49, cap: 0.5, width: 0.9, edge: "#d8d6d2" }),
        era("MO", "2019", "Show-Me State", 2019, null, { ink: "#15285b", cy: 0.505, cap: 0.48, width: 0.9 }),
    ],
    MT: [era("MT", "2010", "Treasure State", 2010, null, { ink: "#f3f3f3", cy: 0.47, cap: 0.42, cx: 0.575, width: 0.7, edge: "#2c2f7e", finish: "paint" })],
    ND: [era("ND", "2016", "Legendary", 2016, null, { ink: "#1b1b1b", cy: 0.49, cap: 0.44, width: 0.88, font: "Plate Flat", finish: "flat" })],
    NE: [
        era("NE", "2017", "Sesquicentennial", 2017, 2022, { ink: "#111111", cy: 0.515, cap: 0.48, width: 0.82, edge: "#d1c6c1" }),
        era("NE", "2023", "2023 design", 2023, null, { ink: "#141c4f", cy: 0.535, cap: 0.47, width: 0.84, font: "Plate Flat", finish: "flat" }),
    ],
    NJ: [
        era("NJ", "1992", "Garden State", 1992, 2013, { ink: "#141414", cy: 0.51, cap: 0.45, width: 0.88, edge: "#e8e4a0" }),
        era("NJ", "2014", "Garden State", 2014, null, { ink: "#141414", cy: 0.511, cap: 0.46, cx: 0.49, width: 0.86, edge: "#a5aecc", font: "Plate Flat", finish: "flat" }),
    ],
    NV: [era("NV", "2001", "Sierra Nevada", 2001, 2016, { ink: "#1d2d6b", cy: 0.587, cap: 0.49, width: 0.87, edge: "#c9c9c7" })],
    NY: [
        era("NY", "1986", "Liberty", 1986, 2001, { ink: "#1f2a66", cy: 0.5, cap: 0.46, width: 0.9, edge: "#d6d6d8" }),
        era("NY", "2010", "Empire Gold", 2010, null, { ink: "#13213f", cy: 0.535, cap: 0.45, cx: 0.51, width: 0.86, edge: "#e2802c" }),
    ],
    OH: [
        era("OH", "1991", "The Heart of It All", 1991, 1995, { ink: "#163f8f", cy: 0.53, cap: 0.45, width: 0.82, edge: "#747775" }),
        era("OH", "1996", "Birthplace of Aviation", 1996, 2000, { ink: "#1d2d6b", cy: 0.51, cap: 0.47, cx: 0.505, width: 0.85, edge: "#b8b69f" }),
        era("OH", "2001", "Bicentennial", 2001, 2003, { ink: "#1d2d6b", cy: 0.527, cap: 0.46, cx: 0.625, width: 0.66, edge: "#c5c9c7" }),
        era("OH", "2004", "Sunburst", 2004, 2010, { ink: "#1d2d6b", cy: 0.53, cap: 0.47, width: 0.88, edge: "#d0d3c8" }),
    ],
    OK: [
        era("OK", "1989", "Osage Shield", 1989, 1994, { ink: "#1f6b3a", cy: 0.545, cap: 0.43, cx: 0.505, width: 0.89, edge: "#d8dccb" }),
        era("OK", "2023", "Imagine That", 2023, 2023, { ink: "#ffffff", cy: 0.505, cap: 0.41, width: 0.9, edge: "#b11e2a", font: "Plate Flat", finish: "flat" }),
        era("OK", "2024", "Imagine That", 2024, null, { ink: "#ffffff", cy: 0.5, cap: 0.42, width: 0.89, edge: "#f2f2f2", font: "Plate Flat", finish: "flat" }),
    ],
    PA: [
        era("PA", "1991", "Keystone State", 1991, 1998, { ink: "#f2c230", cy: 0.517, cap: 0.48, width: 0.87, edge: "#293657", finish: "paint" }),
        era("PA", "1999", "www.state.pa.us", 1999, 2003, { ink: "#1d2d6b", cy: 0.492, cap: 0.47, cx: 0.504, width: 0.86, edge: "#b2b3b2" }),
        era("PA", "2004", "visitPA.com", 2004, 2016, { ink: "#1d2d6b", cy: 0.5, cap: 0.47, cx: 0.49, width: 0.87, edge: "#cecfcf" }),
        era("PA", "2017", "visitPA.com Keystone", 2017, 2024, { ink: "#1d2d6b", cy: 0.488, cap: 0.48, cx: 0.506, width: 0.86, edge: "#abb1b5" }),
        era("PA", "2025", "Let Freedom Ring", 2025, null, { ink: "#13306b", cy: 0.52, cap: 0.46, width: 0.84, edge: "#eeeae0", font: "Plate Flat", finish: "flat" }),
    ],
    SD: [
        era("SD", "1996", "Gold Rushmore", 1996, 1999, { ink: "#107a5c", cy: 0.575, cap: 0.41, width: 0.84, edge: "#dcdcc8" }),
        era("SD", "2000", "Red, white and blue Rushmore", 2000, 2005, { ink: "#2448c0", cy: 0.48, cap: 0.42, width: 0.88, edge: "#dadcdc" }),
        era("SD", "2006", "Full-colour Rushmore", 2006, 2016, { ink: "#2c3a80", cy: 0.535, cap: 0.44, width: 0.88, edge: "#dcdcdc", font: "Plate Flat", finish: "flat" }),
    ],
    TX: [
        era("TX", "1990", "Lone Star flag", 1990, 1999, { ink: "#1c2048", cy: 0.595, cap: 0.47, width: 0.9, edge: "#bdbdbb" }),
        era("TX", "2000", "Space Shuttle", 2000, 2009, { ink: "#1a2350", cy: 0.505, cap: 0.48, cx: 0.505, width: 0.88, edge: "#d8d8dc" }),
        era("TX", "2012", "Texas Classic", 2012, null, { ink: "#141414", cy: 0.55, cap: 0.5, width: 0.92, edge: "#dedede" }),
    ],
    UT: [
        era("UT", "1985", "Ski Utah", 1985, 2007, { ink: "#1d2d6b", cy: 0.585, cap: 0.47, cx: 0.485, width: 0.86, edge: "#d2d0cc" }),
        era("UT", "2017", "In God We Trust", 2017, null, { ink: "#1d2d6b", cy: 0.595, cap: 0.47, cx: 0.645, width: 0.62, edge: "#d4d4d2" }),
    ],
    VA: [
        era("VA", "1993", "Virginia", 1993, 2001, { ink: "#1d2d6b", cy: 0.58, cap: 0.43, width: 0.85, edge: "#c6c8c6" }),
        era("VA", "2002", "Jamestown 400th", 2002, 2005, { ink: "#1d2d6b", cy: 0.524, cap: 0.46, cx: 0.504, width: 0.87, edge: "#bfbfbe" }),
        era("VA", "2006", "Jamestown 2007", 2006, 2007, { ink: "#1d2d6b", cy: 0.518, cap: 0.44, cx: 0.495, width: 0.88, edge: "#e0e2e1" }),
        era("VA", "2008", "Virginia", 2008, 2013, { ink: "#1d2d6b", cy: 0.58, cap: 0.43, width: 0.85, edge: "#c6c8c6" }),
        era("VA", "2014", "Virginia Is for Lovers", 2014, null, { ink: "#1b3b7a", cy: 0.49, cap: 0.43, width: 0.92, edge: "#dedede" }),
    ],
    VT: [era("VT", "1985", "Green Mountain State", 1985, null, { ink: "#f3f3ee", cy: 0.5, cap: 0.43, width: 0.9, edge: "#1d8a5e", finish: "paint" })],
    WA: [
        era("WA", "1987", "Mount Rainier", 1987, 1997, { ink: "#1a2352", cy: 0.565, cap: 0.47, width: 0.88, edge: "#dcdcd4" }),
        era("WA", "1998", "Mount Rainier, red header", 1998, 2023, { ink: "#141a4a", cy: 0.605, cap: 0.47, width: 0.88, edge: "#d8d6d4" }),
        era("WA", "2024", "Mount Rainier", 2024, null, { ink: "#2a2a36", cy: 0.61, cap: 0.46, width: 0.88, edge: "#e2d6ba", font: "Plate Flat", finish: "flat" }),
    ],
    WI: [
        era("WI", "1987", "Red serial", 1987, 1999, { ink: "#c42a2a", cy: 0.525, cap: 0.5, cx: 0.505, width: 0.91, edge: "#d6d8d4" }),
        era("WI", "2000", "America's Dairyland", 2000, null, { ink: "#1b1b1b", cy: 0.53, cap: 0.45, cx: 0.515, width: 0.88, edge: "#dcdcdc" }),
    ],
}

export function eras(code) {
    return STYLES[code] || []
}

/**
 * The design a plate was issued on: by slug if asked for, else by year, else the current one.
 * The footer's site-wide year (if set) wins over the plate's own year.
 */
export function eraFor(code, year = null, slug = null) {
    if (!slug && plateEra.year) year = plateEra.year
    const list = eras(code)
    if (!list.length) return null
    if (slug) {
        const hit = list.find(e => e.slug === slug)
        if (hit) return hit
    }
    if (year) {
        const hit = list.find(e => e.from <= year && (e.to == null || year <= e.to))
        if (hit) return hit
    }
    return list.find(e => e.to == null) || list[list.length - 1]
}

/** The years where at least one state switched designs, for the site-wide picker. */
export const DESIGN_YEARS = [...new Set(Object.values(STYLES).flat().map(e => e.from))].sort((a, b) => a - b)
