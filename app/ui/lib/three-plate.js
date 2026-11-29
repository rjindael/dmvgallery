import * as THREE from "three"
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js"
import { drawPlate, eraFor, fontsReady, H, image, shade, W } from "./plate.js"

// world units: a plate is 3 x 1.5
export const PW = 3
export const PH = PW * (H / W)

function roundedRect(w, h, r) {
    const s = new THREE.Shape()
    const x = -w / 2, y = -h / 2
    s.moveTo(x + r, y)
    s.lineTo(x + w - r, y)
    s.quadraticCurveTo(x + w, y, x + w, y + r)
    s.lineTo(x + w, y + h - r)
    s.quadraticCurveTo(x + w, y + h, x + w - r, y + h)
    s.lineTo(x + r, y + h)
    s.quadraticCurveTo(x, y + h, x, y + h - r)
    s.lineTo(x, y + r)
    s.quadraticCurveTo(x, y, x + r, y)
    return s
}

// a us plate is 12" x 6"; in world units an inch is PW / 12
const INCH = PW / 12

// bolt slots: 7" apart across, 4 3/4" apart up and down, about 1/2" x 5/16"
function slot(cx, cy) {
    const w = 0.5 * INCH, h = 0.3125 * INCH, r = h / 2
    const p = new THREE.Path()
    p.moveTo(cx - w / 2 + r, cy - r)
    p.lineTo(cx + w / 2 - r, cy - r)
    p.absarc(cx + w / 2 - r, cy, r, -Math.PI / 2, Math.PI / 2, false)
    p.lineTo(cx - w / 2 + r, cy + r)
    p.absarc(cx - w / 2 + r, cy, r, Math.PI / 2, Math.PI * 1.5, false)
    return p
}

function plateShape() {
    const shape = roundedRect(PW, PH, 0.55 * INCH)
    for (const x of [-3.5, 3.5]) for (const y of [-2.375, 2.375]) shape.holes.push(slot(x * INCH, y * INCH))
    return shape
}

let bodyGeometry = null
let faceGeometry = null

function geometries() {
    if (!bodyGeometry) {
        const shape = plateShape()
        // thin stamped aluminium; the front sits at z = 0
        bodyGeometry = new THREE.ExtrudeGeometry(shape, {
            depth: 0.014,
            bevelEnabled: true,
            bevelThickness: 0.004,
            bevelSize: 0.004,
            bevelSegments: 2,
            curveSegments: 16,
        })
        bodyGeometry.translate(0, 0, -0.018)
        // the printed face is the same outline with the same holes, its uvs laid back over the 2:1 image
        faceGeometry = new THREE.ShapeGeometry(shape, 24)
        const pos = faceGeometry.attributes.position, uv = faceGeometry.attributes.uv
        for (let k = 0; k < pos.count; k++) uv.setXY(k, pos.getX(k) / PW + 0.5, pos.getY(k) / PH + 0.5)
        uv.needsUpdate = true
        faceGeometry.translate(0, 0, 0.0008)
    }
    return { body: bodyGeometry, face: faceGeometry }
}

export function plateTextures(text, state, { scale = 4, bump = true, year = null, era = null, anisotropy = 4, face = false } = {}) {
    const color = new THREE.CanvasTexture(drawPlate(document.createElement("canvas"), text, state,
        { scale, year, era, mode: face ? "face" : "color" }))
    color.colorSpace = THREE.SRGBColorSpace
    color.anisotropy = anisotropy
    let bumpMap = null
    if (bump) {
        bumpMap = new THREE.CanvasTexture(drawPlate(document.createElement("canvas"), text, state, { scale, mode: "bump", year, era }))
        bumpMap.anisotropy = anisotropy
    }
    return { color, bump: bumpMap }
}

// reflective sheeting has a fine glitter to it; this speckle drives the roughness so
// only some of the beads catch the light at any angle
let speckle = null
function glitter() {
    if (speckle) return speckle
    const c = document.createElement("canvas")
    c.width = c.height = 256
    const ctx = c.getContext("2d")
    const img = ctx.createImageData(256, 256)
    for (let i = 0; i < img.data.length; i += 4) {
        const v = Math.random() < 0.06 ? 40 : 150 + Math.random() * 60
        img.data[i] = img.data[i + 1] = img.data[i + 2] = v
        img.data[i + 3] = 255
    }
    ctx.putImageData(img, 0, 0)
    speckle = new THREE.CanvasTexture(c)
    speckle.wrapS = speckle.wrapT = THREE.RepeatWrapping
    speckle.repeat.set(6, 3)
    return speckle
}

// enamel paint, reflective film, or flat print
const FINISHES = {
    paint: { roughness: 0.28, metalness: 0.15, clearcoat: 0.8, clearcoatRoughness: 0.15, bump: 1.1 },
    sheeting: { roughness: 0.5, metalness: 0.32, clearcoat: 0.25, clearcoatRoughness: 0.4, bump: 0.9, glitter: true },
    flat: { roughness: 0.55, metalness: 0.1, clearcoat: 0.1, clearcoatRoughness: 0.5, bump: 0.12 },
}

/** A plate group: aluminium body + printed, embossed face. */
// ---------- full relief: stamped characters and the lip, as real geometry ----------

const RELIEF = { chars: 0.0156, lip: 0.0072 }  // world units; a plate is 12" = 3 units, so 1/16" and about 1/32"
let reliefPlane = null
let cutout = null

function reliefGeometry() {
    // a finely divided face so the height map has something to move: a vertex every 1/60"
    if (!reliefPlane) {
        reliefPlane = new THREE.PlaneGeometry(PW, PH, 720, 360)
        reliefPlane.translate(0, 0, 0.0008)
    }
    return reliefPlane
}

function plateCutout() {
    // the plate's outline with the bolt slots punched out, as an alpha map for the face
    if (cutout) return cutout
    const c = document.createElement("canvas")
    c.width = 1200
    c.height = 600
    const ctx = c.getContext("2d")
    const k = c.width / PW
    ctx.fillStyle = "#000"
    ctx.fillRect(0, 0, c.width, c.height)
    ctx.fillStyle = "#fff"
    ctx.beginPath()
    ctx.roundRect(0, 0, c.width, c.height, 0.55 * INCH * k)
    ctx.fill()
    ctx.fillStyle = "#000"
    for (const x of [-3.5, 3.5]) for (const y of [-2.375, 2.375]) {
        const w = 0.5 * INCH * k, h = 0.3125 * INCH * k
        const cx = (x * INCH + PW / 2) * k, cy = (PH / 2 - y * INCH) * k
        ctx.beginPath()
        ctx.roundRect(cx - w / 2, cy - h / 2, w, h, h / 2)
        ctx.fill()
    }
    cutout = new THREE.CanvasTexture(c)
    return cutout
}

// signed distance in from the edge of a rounded rectangle, in the same units as its sides
function insideBy(x, y, w, h, r) {
    const qx = Math.abs(x - w / 2) - (w / 2 - r), qy = Math.abs(y - h / 2) - (h / 2 - r)
    const out = Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0)
    return r - out
}

// two box blurs in each direction, about a gaussian: rounds the shoulders of the dies
function soften(a, w, h, radius) {
    const tmp = new Float32Array(a.length)
    const pass = (src, dst, stride, n, lines, step) => {
        for (let l = 0; l < lines; l++) {
            const base = l * step
            let sum = 0
            for (let i = -radius; i <= radius; i++) sum += src[base + Math.min(n - 1, Math.max(0, i)) * stride]
            for (let i = 0; i < n; i++) {
                dst[base + i * stride] = sum / (2 * radius + 1)
                sum += src[base + Math.min(n - 1, i + radius + 1) * stride] - src[base + Math.max(0, i - radius) * stride]
            }
        }
    }
    for (let k = 0; k < 2; k++) {
        pass(a, tmp, 1, w, h, w)
        pass(tmp, a, w, h, w, 1)
    }
}

// the art that's stamped up along with the serial, found in the plate photo by its colour: on a
// painted plate everything in the ink colour (state name, slogan, rim), elsewhere only inside the
// design's `raised` boxes. flat printed plates have none
function stampedArt(out, design, w, h) {
    if (design.finish === "flat") return
    const boxes = design.raised ?? (design.finish === "paint" ? [[0, 0, 1, 1]] : null)
    if (!boxes || !design.ink) return
    const img = image(design.image)
    if (!img.complete || !img.naturalWidth) return
    const c = document.createElement("canvas")
    c.width = w
    c.height = h
    const ctx = c.getContext("2d", { willReadFrequently: true })
    ctx.drawImage(img, 0, 0, w, h)
    const px = ctx.getImageData(0, 0, w, h).data
    const n = parseInt(design.ink.slice(1), 16)
    const ir = (n >> 16) & 255, ig = (n >> 8) & 255, ib = n & 255
    for (const [x0, y0, x1, y1] of boxes) {
        for (let y = Math.floor(y0 * h); y < Math.ceil(y1 * h); y++) {
            for (let x = Math.floor(x0 * w); x < Math.ceil(x1 * w); x++) {
                const i = y * w + x, o = i * 4
                if (px[o + 3] < 128) continue
                const d = Math.hypot(px[o] - ir, px[o + 1] - ig, px[o + 2] - ib)
                // close to the ink: struck a bit shallower than the serial dies
                out[i] = Math.max(out[i], 0.7 * Math.min(1, Math.max(0, (110 - d) / 50)))
            }
        }
    }
}

function reliefMaps(text, state, opts, design, scale) {
    // heights in world units: the stamped characters with rounded shoulders, and the bead pressed
    // around the edge of every plate. printed (flat) plates only get the bead
    const c = drawPlate(document.createElement("canvas"), design?.finish === "flat" ? "" : text, state,
        { scale, mode: "bump", year: opts.year, era: opts.era })
    const w = c.width, h = c.height
    const px = w / 12   // pixels per inch
    const src = c.getContext("2d").getImageData(0, 0, w, h).data
    const chars = new Float32Array(w * h)
    const real = !!design?.image
    if (real) {
        // the bump drawing has the face at #404040 and the serial white
        for (let i = 0; i < chars.length; i++) chars[i] = Math.min(1, Math.max(0, (src[i * 4] - 200) / 55))
        stampedArt(chars, design, w, h)
    } else {
        // the drawn plate's bump: rim #c0c0c0, state name #9a9a9a and caption #808080 are struck
        // shallower than the serial (white)
        for (let i = 0; i < chars.length; i++) {
            const v = src[i * 4]
            chars[i] = v <= 154 ? 0.55 * Math.max(0, v - 64) / 90 : v <= 200 ? 0.55 : 0.55 + 0.45 * (v - 200) / 55
        }
    }
    soften(chars, w, h, Math.max(1, Math.round(0.018 * px)))

    const height = new Float32Array(w * h)
    const corner = 0.55 * px, beadAt = 0.16 * px, beadHalf = 0.085 * px
    for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
            const i = y * w + x
            const d = insideBy(x + 0.5, y + 0.5, w, h, corner)
            const t = (d - beadAt) / beadHalf
            const bead = real && Math.abs(t) < 1 ? RELIEF.lip * (0.5 + 0.5 * Math.cos(Math.PI * t)) : 0
            // dies come up to a flat top: ease the blurred mask into a plateau
            const m = chars[i], die = RELIEF.chars * m * m * (3 - 2 * m)
            height[i] = Math.max(bead, die)
        }
    }

    // displacement moves the vertices; the normal map, worked out from the same heights, is what
    // makes the sides of the characters and the bead catch the light properly
    const top = Math.max(RELIEF.chars, RELIEF.lip)
    const disp = document.createElement("canvas"), norm = document.createElement("canvas")
    disp.width = norm.width = w
    disp.height = norm.height = h
    const dctx = disp.getContext("2d"), nctx = norm.getContext("2d")
    const dimg = dctx.createImageData(w, h), nimg = nctx.createImageData(w, h)
    const step = PW / w
    for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
            const i = y * w + x, o = i * 4
            const v = Math.round((height[i] / top) * 255)
            dimg.data[o] = dimg.data[o + 1] = dimg.data[o + 2] = v
            dimg.data[o + 3] = 255
            const dx = (height[y * w + Math.min(w - 1, x + 1)] - height[y * w + Math.max(0, x - 1)]) / (2 * step)
            const dy = (height[Math.min(h - 1, y + 1) * w + x] - height[Math.max(0, y - 1) * w + x]) / (2 * step)
            // image rows run down the plate, tangent space y runs up it
            let nx = -dx, ny = dy, nz = 1
            const l = Math.hypot(nx, ny, nz)
            nimg.data[o] = Math.round((nx / l * 0.5 + 0.5) * 255)
            nimg.data[o + 1] = Math.round((ny / l * 0.5 + 0.5) * 255)
            nimg.data[o + 2] = Math.round((nz / l * 0.5 + 0.5) * 255)
            nimg.data[o + 3] = 255
        }
    }
    dctx.putImageData(dimg, 0, 0)
    nctx.putImageData(nimg, 0, 0)
    const displacement = new THREE.CanvasTexture(disp), normal = new THREE.CanvasTexture(norm)
    normal.anisotropy = displacement.anisotropy = opts.anisotropy ?? 4
    return { displacement, normal, scale: top }
}

export function plateMesh(text, state, opts = {}) {
    const g = geometries()
    // the single plate viewer gets real relief; the gallery wall keeps the light flat version
    const full = opts.relief !== false && opts.bump !== false
    // with real relief the geometry does the light and shade, so the face is painted without the
    // drawn-on die highlights
    const { color, bump } = plateTextures(text, state, { ...opts, bump: full ? false : opts.bump, face: full })
    const design = opts.era && typeof opts.era === "object" ? opts.era : eraFor(state.code, opts.year, opts.era)
    const edge = new THREE.MeshStandardMaterial({
        color: design?.edge || shade(state.style?.bg || "#dddddd", -0.15),
        metalness: 0.85,
        roughness: 0.35,
    })
    const finish = FINISHES[design?.finish] ?? { roughness: 0.42, metalness: 0.25, clearcoat: 0, clearcoatRoughness: 0, bump: 0.9 }
    const relief = full ? reliefMaps(text, state, opts, design, Math.min(opts.scale ?? 4, 4)) : null
    const face = new THREE.MeshPhysicalMaterial({
        map: color,
        bumpMap: full ? null : bump,
        bumpScale: bump ? finish.bump : 0,
        normalMap: relief?.normal ?? null,
        displacementMap: relief?.displacement ?? null,
        displacementScale: relief?.scale ?? 0,
        alphaMap: full ? plateCutout() : null,
        metalness: finish.metalness,
        roughness: finish.roughness,
        roughnessMap: finish.glitter ? glitter() : null,
        clearcoat: finish.clearcoat,
        clearcoatRoughness: finish.clearcoatRoughness,
        transparent: true,
        alphaTest: 0.5,
    })
    const group = new THREE.Group()
    const bodyMesh = new THREE.Mesh(g.body, edge)
    const faceMesh = new THREE.Mesh(full ? reliefGeometry() : g.face, face)
    group.add(bodyMesh, faceMesh)
    group.userData.dispose = () => {
        color.dispose()
        bump?.dispose()
        relief?.displacement.dispose()
        relief?.normal.dispose()
        edge.dispose()
        face.dispose()
    }
    group.userData.face = faceMesh
    return group
}

export function setupRenderer(canvas, { alpha = true, preserve = false, maxPixelRatio = 2 } = {}) {
    const renderer = new THREE.WebGLRenderer({
        canvas, antialias: true, alpha, powerPreference: "high-performance", preserveDrawingBuffer: preserve,
    })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, maxPixelRatio))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.05
    return renderer
}

export function environment(renderer, scene) {
    const pmrem = new THREE.PMREMGenerator(renderer)
    const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
    scene.environment = env
    pmrem.dispose()
    return env
}

export function webglAvailable() {
    try {
        const c = document.createElement("canvas")
        return !!(window.WebGLRenderingContext && (c.getContext("webgl2") || c.getContext("webgl")))
    } catch {
        return false
    }
}

export function reducedMotion() {
    return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
}

export { fontsReady, THREE }
