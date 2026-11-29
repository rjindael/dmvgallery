// Shared plate drawing. The svg component and the canvas textures for the
// 3d views both read their layout from here so they look the same.

import { eraFor, FONT_FAMILIES, FONT_METRICS, STYLES } from "./plate-styles.js"

export const W = 300
export const H = 150

// bolt slots where real plates have them (and where the 3d plate is cut): 7" apart across,
// 4 3/4" up and down, 1/2" x 5/16". a 12" plate is W wide, so an inch is W / 12
const INCH = W / 12
export const SLOTS = [-3.5, 3.5].flatMap(x => [-2.375, 2.375].map(y => ({ x: W / 2 + x * INCH, y: H / 2 + y * INCH })))
export const SLOT_W = 0.5 * INCH
export const SLOT_H = 0.3125 * INCH

const CA_SYMBOLS = { "#": "✋", "$": "♥", "+": "✚", "&": "★" }

export const STATUS = {
    denied: { label: "Denied", ink: "var(--color-denied)", mark: "x" },
    banned: { label: "Banned", ink: "var(--color-banned)", mark: "gavel" },
    recalled: { label: "Recalled", ink: "var(--color-recalled)" },
    approved: { label: "Approved", ink: "var(--color-approved)", mark: "check" },
    unknown: { label: "Not recorded", ink: "var(--color-unknown)" },
}

const FALLBACK = { name: "", caption: "", style: { bg: "#f4f4f0", text: "#1d2d6b", header: "#1d2d6b", header_style: "block" } }

export function stateInfo(states, code) {
    return (states && states[code]) || { ...FALLBACK, code }
}

/** Plate text for reading: california's symbol keys come out as the symbols. */
export function plateText(text, code) {
    return display(text, code)
}

export function display(text, code) {
    if (!text) return ""
    if (code !== "CA") return text
    return [...text].map(c => CA_SYMBOLS[c] ?? c).join("")
}

/**
 * Where the characters go on a real plate design: font size, baseline and
 * squeeze, all in the W x H box.
 */
export function eraLayout(text, era) {
    const chars = era.symbols ? [...text].map(c => era.symbols[c] ?? c).join("") : text
    const metrics = FONT_METRICS[era.font] ?? { cap: 0.998, advance: 0.52 }
    const cap = era.cap * H
    const size = cap / metrics.cap
    const n = [...chars].length
    const natural = n * size * metrics.advance
    const max = era.width * W
    return {
        text: chars,
        size,
        x: (era.cx ?? 0.5) * W,
        baseline: era.cy * H + cap / 2,
        squeeze: natural > max ? max : null,
        maxWidth: max,
    }
}

export function layout(text, state) {
    const shown = display(text, state.code)
    const len = [...shown].length
    // squeeze long plates instead of letting them run off the edge
    const size = len <= 5 ? 76 : len <= 7 ? 72 : 64
    const maxWidth = 262
    const natural = len * size * 0.52
    return {
        text: shown,
        size,
        squeeze: natural > maxWidth ? maxWidth : null,
        header: state.name,
        caption: state.caption,
        style: state.style || FALLBACK.style,
    }
}

const BLOCK = "Roboto, Arial, sans-serif"
const SCRIPT = "'Brush Script MT', 'Segoe Script', 'URW Chancery L', cursive"

export const FONTS = { block: BLOCK, script: SCRIPT, plate: "\"Plate US\", Roboto, sans-serif" }

function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath()
    ctx.moveTo(x + r, y)
    ctx.arcTo(x + w, y, x + w, y + h, r)
    ctx.arcTo(x + w, y + h, x, y + h, r)
    ctx.arcTo(x, y + h, x, y, r)
    ctx.arcTo(x, y, x + w, y, r)
    ctx.closePath()
}

function fitText(ctx, text, maxWidth) {
    const w = ctx.measureText(text).width
    return w > maxWidth ? maxWidth / w : 1
}

/**
 * Paint a plate on a canvas. mode "color" is the visible face, mode "bump"
 * is a height map (white = raised) for the 3d material, and "face" is the
 * visible face without drawn-on die shading, for 3d with real relief.
 */
export function drawPlate(canvas, text, state, { mode = "color", scale = 4, year = null, era = null } = {}) {
    const ctx = canvas.getContext("2d")
    canvas.width = W * scale
    canvas.height = H * scale
    ctx.setTransform(scale, 0, 0, scale, 0, 0)
    const design = era && typeof era === "object" ? era : eraFor(state.code, year ?? state.year, era)
    if (design) return drawReal(ctx, canvas, text, design, mode)
    const l = layout(text, state)
    const bump = mode === "bump"

    ctx.clearRect(0, 0, W, H)
    roundRect(ctx, 1, 1, W - 2, H - 2, 12)
    if (bump) {
        ctx.fillStyle = "#404040"
        ctx.fill()
    } else {
        const g = ctx.createLinearGradient(0, 0, 0, H)
        g.addColorStop(0, l.style.bg)
        g.addColorStop(1, shade(l.style.bg, -0.08))
        ctx.fillStyle = g
        ctx.fill()
    }

    // raised rim
    roundRect(ctx, 6, 6, W - 12, H - 12, 9)
    ctx.lineWidth = 2.5
    ctx.strokeStyle = bump ? "#c0c0c0" : shade(l.style.bg, -0.25)
    ctx.stroke()

    // bolt holes
    for (const { x, y } of SLOTS) {
        roundRect(ctx, x - SLOT_W / 2, y - SLOT_H / 2, SLOT_W, SLOT_H, SLOT_H / 2)
        ctx.fillStyle = bump ? "#000" : "rgba(0,0,0,.55)"
        ctx.fill()
    }

    ctx.textAlign = "center"
    ctx.textBaseline = "alphabetic"

    // state name
    ctx.fillStyle = bump ? "#9a9a9a" : l.style.header
    if (l.style.header_style === "script") {
        ctx.font = `italic 30px ${SCRIPT}`
    } else {
        ctx.font = `600 22px ${BLOCK}`
    }
    const header = l.style.header_style === "script" ? l.header : l.header.toUpperCase()
    const hs = fitText(ctx, header, 160)
    ctx.save()
    ctx.translate(W / 2, 40)
    ctx.scale(hs, 1)
    ctx.fillText(header, 0, 0)
    ctx.restore()

    // the plate itself
    ctx.font = `${l.size}px "Plate US"`  // the usual us die shapes, until a state has its own design
    ctx.fillStyle = bump ? "#ffffff" : l.style.text
    const s = fitText(ctx, l.text, 262)
    ctx.save()
    ctx.translate(W / 2, 112)
    ctx.scale(s, 1)
    if (mode === "color") {
        ctx.shadowColor = "rgba(0,0,0,.25)"
        ctx.shadowOffsetY = 1.5
        ctx.shadowBlur = 1
    }
    ctx.fillText(l.text, 0, 0)
    ctx.restore()

    if (l.caption) {
        ctx.font = `500 11px ${BLOCK}`
        ctx.fillStyle = bump ? "#808080" : l.style.header
        const cs = fitText(ctx, l.caption, 120)
        ctx.save()
        ctx.translate(W / 2, 137)
        ctx.scale(cs, 1)
        ctx.fillText(l.caption, 0, 0)
        ctx.restore()
    }

    return canvas
}

function drawReal(ctx, canvas, text, era, mode) {
    const bump = mode === "bump"
    const l = eraLayout(text, era)
    ctx.clearRect(0, 0, W, H)
    if (bump) {
        // flat plate, raised characters: the photo already carries the rim and holes
        roundRect(ctx, 0, 0, W, H, 12)
        ctx.fillStyle = "#404040"
        ctx.fill()
    } else {
        const img = image(era.image)
        ctx.imageSmoothingQuality = "high"
        if (img.complete && img.naturalWidth) ctx.drawImage(img, 0, 0, W, H)
    }
    ctx.font = `${l.size}px "${era.font}"`
    ctx.textAlign = "center"
    ctx.textBaseline = "alphabetic"
    const s = fitText(ctx, l.text, l.maxWidth)
    ctx.save()
    ctx.translate(l.x, l.baseline)
    ctx.scale(s, 1)
    if (bump) {
        ctx.fillStyle = "#ffffff"
        ctx.fillText(l.text, 0, 0)
    } else {
        if (mode === "color" && era.finish !== "flat") {
            // stamped dies: a lit top edge and a shadow under, like the metal catches light
            ctx.fillStyle = "rgba(255,255,255,.7)"
            ctx.fillText(l.text, -0.5, -0.6)
            ctx.fillStyle = "rgba(0,0,0,.35)"
            ctx.fillText(l.text, 0.7, 1.1)
        }
        ctx.fillStyle = era.ink
        ctx.fillText(l.text, 0, 0)
    }
    ctx.restore()
    return canvas
}

const images = new Map()

export function image(src) {
    let img = images.get(src)
    if (!img) {
        img = new Image()
        img.decoding = "async"
        img.src = src
        images.set(src, img)
    }
    return img
}

export function shade(hex, amount) {
    const n = parseInt(hex.slice(1), 16)
    let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255
    const f = amount < 0 ? 0 : 255
    const p = Math.abs(amount)
    r = Math.round((f - r) * p + r)
    g = Math.round((f - g) * p + g)
    b = Math.round((f - b) * p + b)
    return `#${((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1)}`
}

/** Fonts and plate photos, so canvas drawing doesn't catch them half loaded. */
export function fontsReady() {
    const waits = []
    if (document.fonts) {
        waits.push(document.fonts.load(`600 80px Roboto`))
        for (const f of FONT_FAMILIES) waits.push(document.fonts.load(`60px "${f}"`))
    }
    for (const list of Object.values(STYLES)) {
        for (const e of list) {
            const img = image(e.image)
            waits.push(img.complete ? Promise.resolve() : img.decode().catch(() => {}))
        }
    }
    return Promise.all(waits).catch(() => {})
}

export { eraFor }
