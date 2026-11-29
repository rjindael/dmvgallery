import * as THREE from "three"
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js"
import { drawPlate, eraFor, fontsReady, H, shade, W } from "./plate.js"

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

export function plateTextures(text, state, { scale = 4, bump = true, year = null, era = null, anisotropy = 4 } = {}) {
    const color = new THREE.CanvasTexture(drawPlate(document.createElement("canvas"), text, state, { scale, year, era }))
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

const RELIEF = { chars: 0.016, lip: 0.011 }  // world units; a plate is 12" = 3 units, so ~1/16" and ~3/64"
let reliefGeometry = null
let cutout = null

function relief() {
    // a finely divided face so the height map has something to move
    if (!reliefGeometry) {
        reliefGeometry = new THREE.PlaneGeometry(PW, PH, 720, 360)
        reliefGeometry.translate(0, 0, 0.0008)
    }
    return reliefGeometry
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

function heightMap(text, state, opts, design, scale) {
    // black = the flat face. the lip is a soft ridge a quarter inch in from the edge; stamped
    // characters are raised with rounded shoulders. printed (flat) plates only get the lip
    const c = drawPlate(document.createElement("canvas"), design?.finish === "flat" ? "" : text, state,
        { scale, mode: "bump", year: opts.year, era: opts.era })
    const ctx = c.getContext("2d")
    const w = c.width, h = c.height, k = w / PW
    const img = ctx.getImageData(0, 0, w, h)
    // the bump drawing puts the face at grey and the characters at white; turn that into heights
    for (let i = 0; i < img.data.length; i += 4) {
        const v = img.data[i] > 200 ? 255 : 0
        img.data[i] = img.data[i + 1] = img.data[i + 2] = Math.round(v * RELIEF.chars / (RELIEF.chars + 0.002))
    }
    ctx.putImageData(img, 0, 0)
    // round the die shoulders
    ctx.filter = `blur(${Math.max(1, w / 900)}px)`
    ctx.drawImage(c, 0, 0)
    ctx.filter = "none"
    // the lip
    ctx.globalCompositeOperation = "lighten"
    ctx.strokeStyle = `rgb(${[1, 1, 1].map(() => Math.round(255 * RELIEF.lip / RELIEF.chars)).join(",")})`
    ctx.lineWidth = 0.16 * INCH * k
    ctx.filter = `blur(${0.05 * INCH * k}px)`
    const inset = 0.32 * INCH * k
    ctx.beginPath()
    ctx.roundRect(inset, inset, w - 2 * inset, h - 2 * inset, 0.4 * INCH * k)
    ctx.stroke()
    ctx.filter = "none"
    ctx.globalCompositeOperation = "source-over"
    const t = new THREE.CanvasTexture(c)
    t.anisotropy = opts.anisotropy ?? 4
    return t
}

export function plateMesh(text, state, opts = {}) {
    const g = geometries()
    const { color, bump } = plateTextures(text, state, opts)
    const design = opts.era && typeof opts.era === "object" ? opts.era : eraFor(state.code, opts.year, opts.era)
    const edge = new THREE.MeshStandardMaterial({
        color: design?.edge || shade(state.style?.bg || "#dddddd", -0.15),
        metalness: 0.85,
        roughness: 0.35,
    })
    const finish = FINISHES[design?.finish] ?? { roughness: 0.42, metalness: 0.25, clearcoat: 0, clearcoatRoughness: 0, bump: 0.9 }
    // the single plate viewer gets real relief; the gallery wall keeps the light flat version
    const full = opts.relief !== false && opts.bump !== false
    const height = full ? heightMap(text, state, opts, design, Math.min(opts.scale ?? 4, 4)) : null
    const face = new THREE.MeshPhysicalMaterial({
        map: color,
        bumpMap: full ? height : bump,
        bumpScale: full ? 2.4 : bump ? finish.bump : 0,
        displacementMap: height,
        displacementScale: full ? RELIEF.chars : 0,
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
    const faceMesh = new THREE.Mesh(full ? relief() : g.face, face)
    group.add(bodyMesh, faceMesh)
    group.userData.dispose = () => {
        color.dispose()
        bump?.dispose()
        height?.dispose()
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
