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
    AR: [era("AR", "2006", "Diamond", 2006, null, { ink: "#151515", cy: 0.58, cap: 0.46, cx: 0.51, width: 0.9, edge: "#d9d9d9" })],
    GA: [era("GA", "2012", "Peach State", 2012, null, { ink: "#2e2e33", cy: 0.525, cap: 0.44, cx: 0.52, width: 0.82, edge: "#e9e2d2" })],
    MT: [era("MT", "2010", "Treasure State", 2010, null, { ink: "#f3f3f3", cy: 0.47, cap: 0.42, cx: 0.575, width: 0.7, edge: "#2c2f7e", finish: "paint" })],
    NJ: [era("NJ", "1992", "Garden State", 1992, null, { ink: "#141414", cy: 0.51, cap: 0.45, width: 0.88, edge: "#e8e4a0" })],
    PA: [era("PA", "2025", "Let Freedom Ring", 2025, null, { ink: "#13306b", cy: 0.52, cap: 0.46, width: 0.84, edge: "#eeeae0", font: "Plate Flat", finish: "flat" })],
    VA: [era("VA", "2014", "Virginia Is for Lovers", 2014, null, { ink: "#1b3b7a", cy: 0.49, cap: 0.43, width: 0.92, edge: "#dedede" })],
    NY: [era("NY", "2010", "Empire Gold", 2010, null, { ink: "#13213f", cy: 0.535, cap: 0.45, cx: 0.51, width: 0.86, edge: "#e2802c" })],
    TX: [era("TX", "2012", "Texas Classic", 2012, null, { ink: "#141414", cy: 0.55, cap: 0.5, width: 0.92, edge: "#dedede" })],
    VT: [era("VT", "1985", "Green Mountain State", 1985, null, { ink: "#f3f3ee", cy: 0.5, cap: 0.43, width: 0.9, edge: "#1d8a5e", finish: "paint" })],
    WI: [era("WI", "2000", "America's Dairyland", 2000, null, { ink: "#1b1b1b", cy: 0.53, cap: 0.45, cx: 0.515, width: 0.88, edge: "#dcdcdc" })],
    AZ: [era("AZ", "1996", "Desert sunset", 1996, null, { ink: "#2d6b7a", cy: 0.5, cap: 0.47, cx: 0.54, width: 0.76, edge: "#e6dcc0", finish: "flat" })],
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
    DC: [
        era("DC", "2002", "Taxation Without Representation", 2002, 2012, { ink: "#1e2f9d", cy: 0.515, cap: 0.46, width: 0.9 }),
        era("DC", "2013", "District of Columbia", 2013, 2016, { ink: "#1e2f9d", cy: 0.5, cap: 0.45, width: 0.9 }),
        era("DC", "2017", "End Taxation Without Representation", 2017, null, { ink: "#1e2f9d", cy: 0.525, cap: 0.44, width: 0.9 }),
    ],
    KS: [era("KS", "2024", "To the Stars", 2024, null, { ink: "#141414", cy: 0.55, cap: 0.44, cx: 0.575, width: 0.72, edge: "#e9d7a6", font: "Plate Flat", finish: "flat" })],
    MA: [era("MA", "1987", "Spirit of America", 1987, null, { ink: "#c8202f", cy: 0.53, cap: 0.46, width: 0.9, edge: "#dcdcdc" })],
    MI: [
        era("MI", "2007", "michigan.gov", 2007, 2012, { ink: "#173a60", cy: 0.545, cap: 0.46, width: 0.9 }),
        era("MI", "2013", "Pure Michigan", 2013, null, { ink: "#1430c0", cy: 0.515, cap: 0.43, width: 0.88 }),
    ],
    MO: [era("MO", "2019", "Show-Me State", 2019, null, { ink: "#15285b", cy: 0.505, cap: 0.48, width: 0.9 })],
    ND: [era("ND", "2016", "Legendary", 2016, null, { ink: "#1b1b1b", cy: 0.49, cap: 0.44, width: 0.88, font: "Plate Flat", finish: "flat" })],
    NE: [era("NE", "2023", "2023 design", 2023, null, { ink: "#141c4f", cy: 0.535, cap: 0.47, width: 0.84, font: "Plate Flat", finish: "flat" })],
    OK: [era("OK", "2023", "Imagine That", 2023, null, { ink: "#ffffff", cy: 0.505, cap: 0.41, width: 0.9, edge: "#b11e2a", font: "Plate Flat", finish: "flat" })],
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
