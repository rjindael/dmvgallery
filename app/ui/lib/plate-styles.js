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
//   from/to years the design was issued (to: null = still current)

import caScript from "../assets/plates/CA/1987.webp"

export const STYLES = {
    CA: [
        {
            slug: "script",
            name: "Red script",
            from: 1987,
            to: null,
            image: caScript,
            font: "Plate CA",
            ink: "#1f2a64",
            cy: 0.635,
            cap: 0.4,
            width: 0.86,
            edge: "#e6e6e6",
            // the dies for these symbols sit on the keys DMV uses for them
            symbols: { "✋": "#", "♥": "$", "★": "&", "✚": "+" },
        },
    ],
}

export const FONT_FAMILIES = ["Plate CA"]

export function eras(code) {
    return STYLES[code] || []
}

/** The design a plate was issued on: by slug if asked for, else by year, else the current one. */
export function eraFor(code, year = null, slug = null) {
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

export function eraLabel(e) {
    return `${e.name} (${e.from}–${e.to ?? "now"})`
}
