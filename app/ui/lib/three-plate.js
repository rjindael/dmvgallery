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

let bodyGeometry = null
let faceGeometry = null

function geometries() {
    if (!bodyGeometry) {
        bodyGeometry = new THREE.ExtrudeGeometry(roundedRect(PW, PH, 0.12), {
            depth: 0.03,
            bevelEnabled: true,
            bevelThickness: 0.012,
            bevelSize: 0.012,
            bevelSegments: 2,
            curveSegments: 6,
        })
        bodyGeometry.translate(0, 0, -0.045)
        faceGeometry = new THREE.PlaneGeometry(PW, PH)
        faceGeometry.translate(0, 0, 0.0005)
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
    paint: { roughness: 0.28, metalness: 0.15, clearcoat: 0.8, clearcoatRoughness: 0.15, bump: 2.6 },
    sheeting: { roughness: 0.5, metalness: 0.32, clearcoat: 0.25, clearcoatRoughness: 0.4, bump: 2.2, glitter: true },
    flat: { roughness: 0.55, metalness: 0.1, clearcoat: 0.1, clearcoatRoughness: 0.5, bump: 0.25 },
}

/** A plate group: aluminium body + printed, embossed face. */
export function plateMesh(text, state, opts = {}) {
    const g = geometries()
    const { color, bump } = plateTextures(text, state, opts)
    const design = opts.era && typeof opts.era === "object" ? opts.era : eraFor(state.code, opts.year, opts.era)
    const edge = new THREE.MeshStandardMaterial({
        color: design?.edge || shade(state.style?.bg || "#dddddd", -0.15),
        metalness: 0.85,
        roughness: 0.35,
    })
    const finish = FINISHES[design?.finish] ?? { roughness: 0.42, metalness: 0.25, clearcoat: 0, clearcoatRoughness: 0, bump: 2.2 }
    const face = new THREE.MeshPhysicalMaterial({
        map: color,
        bumpMap: bump,
        bumpScale: bump ? finish.bump : 0,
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
    const faceMesh = new THREE.Mesh(g.face, face)
    group.add(bodyMesh, faceMesh)
    group.userData.dispose = () => {
        color.dispose()
        bump?.dispose()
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
