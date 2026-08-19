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
    const face = new THREE.MeshStandardMaterial({
        map: color,
        bumpMap: bump,
        bumpScale: bump ? 2.2 : 0,
        metalness: 0.25,
        roughness: 0.42,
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
