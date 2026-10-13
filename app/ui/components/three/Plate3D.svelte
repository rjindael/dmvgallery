<script>
    import { onMount } from "svelte"
    import { page } from "circus"
    import Plate from "../Plate.svelte"
    import { stateInfo } from "../../lib/plate.js"
    import { plateEra } from "../../lib/era.svelte.js"
    import {
        PH, PW, THREE, environment, fontsReady, plateMesh, reducedMotion, setupRenderer, webglAvailable,
    } from "../../lib/three-plate.js"

    let { text, code, year = null, era = null, height = "h-80" } = $props()

    let canvas = $state()
    let wrap = $state()
    let fallback = $state(false)
    let dragging = $state(false)
    let zoomed = $state(false)
    let api = null

    let info = $derived({ ...stateInfo(page.props.stateMap, code), code })

    onMount(() => {
        if (!webglAvailable()) {
            fallback = true
            return
        }
        const renderer = setupRenderer(canvas, { preserve: true, maxPixelRatio: 3 })
        const anisotropy = renderer.capabilities.getMaxAnisotropy()
        // big enough to stay sharp at full zoom, small enough for any gpu
        const scale = Math.min(10, renderer.capabilities.maxTextureSize / 300)
        const scene = new THREE.Scene()
        const env = environment(renderer, scene)
        const camera = new THREE.PerspectiveCamera(32, 2, 0.1, 50)
        camera.position.set(0, 0, 5)

        const key = new THREE.PointLight(0xffffff, 18, 20)
        key.position.set(1.5, 1.5, 3)
        scene.add(key, new THREE.AmbientLight(0xffffff, 0.35))

        let plate = null
        let alive = true
        const pivot = new THREE.Group()
        scene.add(pivot)

        async function build() {
            await fontsReady()
            if (!alive) return
            if (plate) {
                pivot.remove(plate)
                plate.userData.dispose()
            }
            plate = plateMesh(text, info, { year, era, scale, anisotropy })
            pivot.add(plate)
        }

        let rx = 0, ry = -0.35, vx = 0, vy = 0
        // phone tilt is layered on top of the drag rotation instead of replacing it
        let tx = 0, ty = 0
        let lastX = 0, lastY = 0, idle = 0
        const still = reducedMotion()

        // zoom and pan: the camera slides over the plate, the plate itself only rotates
        const MAX_ZOOM = 4
        let zoom = 1, panX = 0, panY = 0, baseZ = 5
        const pointers = new Map()
        let pinch = null, panning = false

        function ndc(clientX, clientY) {
            const r = canvas.getBoundingClientRect()
            return [((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1]
        }
        function halfHeight(z) {
            return (baseZ / z) * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))
        }
        function clampPan() {
            const slack = 1 - 1 / zoom
            panX = Math.max(-PW / 2 * slack, Math.min(PW / 2 * slack, panX))
            panY = Math.max(-PH / 2 * slack, Math.min(PH / 2 * slack, panY))
        }
        function zoomAt(factor, clientX, clientY) {
            const [nx, ny] = clientX == null ? [0, 0] : ndc(clientX, clientY)
            const h = halfHeight(zoom)
            const wx = panX + nx * h * camera.aspect, wy = panY + ny * h
            zoom = Math.max(1, Math.min(MAX_ZOOM, zoom * factor))
            const h2 = halfHeight(zoom)
            panX = wx - nx * h2 * camera.aspect
            panY = wy - ny * h2
            clampPan()
            zoomed = zoom > 1.01
            idle = 0
        }
        function panBy(dx, dy) {
            const r = canvas.getBoundingClientRect()
            const h = halfHeight(zoom)
            panX -= (dx / r.width) * 2 * h * camera.aspect
            panY += (dy / r.height) * 2 * h
            clampPan()
        }
        function reset() {
            zoom = 1
            panX = panY = 0
            zoomed = false
        }

        function down(e) {
            pointers.set(e.pointerId, [e.clientX, e.clientY])
            canvas.setPointerCapture(e.pointerId)
            if (pointers.size === 2) {
                const [a, b] = [...pointers.values()]
                pinch = { dist: Math.hypot(a[0] - b[0], a[1] - b[1]), mid: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] }
                dragging = false
                return
            }
            dragging = true
            panning = e.shiftKey || e.button === 2
            lastX = e.clientX
            lastY = e.clientY
        }
        function move(e) {
            const [nx, ny] = ndc(e.clientX, e.clientY)
            key.position.set(nx * 3, ny * 2, 3)
            if (pointers.has(e.pointerId)) pointers.set(e.pointerId, [e.clientX, e.clientY])
            if (pinch && pointers.size === 2) {
                const [a, b] = [...pointers.values()]
                const dist = Math.hypot(a[0] - b[0], a[1] - b[1]), mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
                zoomAt(dist / pinch.dist, mid[0], mid[1])
                panBy(mid[0] - pinch.mid[0], mid[1] - pinch.mid[1])
                pinch = { dist, mid }
                return
            }
            if (!dragging) return
            if (panning) {
                panBy(e.clientX - lastX, e.clientY - lastY)
            } else {
                vy = (e.clientX - lastX) * 0.008
                vx = (e.clientY - lastY) * 0.008
                ry += vy
                rx += vx
            }
            lastX = e.clientX
            lastY = e.clientY
            idle = 0
        }
        function up(e) {
            pointers.delete(e.pointerId)
            if (pointers.size < 2) pinch = null
            if (!pointers.size) dragging = panning = false
            canvas.releasePointerCapture?.(e.pointerId)
        }
        function wheel(e) {
            // scrolling over the plate zooms it. once it's all the way out (or in), the page scrolls again
            const factor = Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.002))
            if ((factor < 1 && zoom <= 1) || (factor > 1 && zoom >= MAX_ZOOM)) return
            e.preventDefault()
            zoomAt(factor, e.clientX, e.clientY)
        }
        const noMenu = e => e.preventDefault()
        function tilt(e) {
            if (e.beta == null) return
            tx = THREE.MathUtils.degToRad(Math.max(-30, Math.min(30, e.beta - 45))) * 0.6
            ty = THREE.MathUtils.degToRad(Math.max(-30, Math.min(30, e.gamma))) * 0.8
        }
        canvas.addEventListener("pointerdown", down)
        canvas.addEventListener("pointermove", move)
        canvas.addEventListener("pointerup", up)
        canvas.addEventListener("pointercancel", up)
        canvas.addEventListener("wheel", wheel, { passive: false })
        canvas.addEventListener("dblclick", reset)
        canvas.addEventListener("contextmenu", noMenu)
        window.addEventListener("deviceorientation", tilt)

        function resize() {
            const { width, height } = wrap.getBoundingClientRect()
            renderer.setSize(width, height, false)
            camera.aspect = width / height
            // keep the whole plate in frame on narrow screens
            baseZ = camera.aspect < 1.6 ? 5 * (1.6 / camera.aspect) * 0.9 : 5
            camera.updateProjectionMatrix()
        }
        const ro = new ResizeObserver(resize)
        ro.observe(wrap)
        resize()

        let frame
        const clock = new THREE.Clock()
        function loop() {
            frame = requestAnimationFrame(loop)
            const dt = Math.min(clock.getDelta(), 0.05)
            const t = clock.elapsedTime
            if (!dragging) {
                vx *= 0.92
                vy *= 0.92
                rx += vx
                ry += vy
                idle += dt
                if (idle > 2.5 && !still && zoom < 1.01) {
                    // drift back to a gentle sway
                    ry += (Math.sin(t * 0.6) * 0.35 - ry) * 0.02
                    rx += (Math.sin(t * 0.4) * 0.12 - rx) * 0.02
                }
            }
            rx = Math.max(-1.2, Math.min(1.2, rx))
            pivot.rotation.set(rx + tx, ry + ty, 0)
            camera.position.x += (panX - camera.position.x) * 0.25
            camera.position.y += (panY - camera.position.y) * 0.25
            camera.position.z += (baseZ / zoom - camera.position.z) * 0.25
            renderer.render(scene, camera)
        }

        build().then(() => alive && loop())

        api = { rebuild: build, zoomBy: f => zoomAt(f), reset }

        return () => {
            alive = false
            cancelAnimationFrame(frame)
            ro.disconnect()
            window.removeEventListener("deviceorientation", tilt)
            plate?.userData.dispose()
            env.dispose()
            renderer.dispose()
            renderer.forceContextLoss()
            api = null
        }
    })

    $effect(() => {
        // rebuild the texture when the text or state changes (e.g. the plate checker)
        text, code, year, era, plateEra.year
        api?.rebuild()
    })

    // iOS only hands out motion events after the user says yes
    let needsMotionPermission = $state(
        typeof DeviceOrientationEvent !== "undefined" && typeof DeviceOrientationEvent.requestPermission === "function",
    )

    function askMotion() {
        DeviceOrientationEvent.requestPermission().finally(() => (needsMotionPermission = false))
    }

    export function zoomIn() {
        api?.zoomBy(1.4)
    }

    export function zoomOut() {
        api?.zoomBy(1 / 1.4)
    }

    export function resetView() {
        api?.reset()
    }

    export function snapshot() {
        return canvas?.toDataURL("image/png")
    }
</script>

<div bind:this={wrap} class="relative w-full {height}">
    {#if fallback}
        <div class="mx-auto flex h-full max-w-md items-center">
            <Plate {text} {code} {year} {era} />
        </div>
    {:else}
        <canvas bind:this={canvas} class="h-full w-full touch-pan-y {dragging ? 'cursor-grabbing' : 'cursor-grab'}"
            aria-label="{text} plate in 3D, drag to rotate"></canvas>
        <div class="absolute right-2 bottom-2 flex border border-line bg-surface text-sm" role="group" aria-label="Zoom">
            <button type="button" onclick={zoomOut} class="h-8 w-8 hover:bg-wash" aria-label="Zoom out">−</button>
            <button type="button" onclick={zoomIn} class="h-8 w-8 border-l border-line hover:bg-wash" aria-label="Zoom in">+</button>
            <button type="button" onclick={resetView} disabled={!zoomed} class="h-8 border-l border-line px-2.5 text-xs hover:bg-wash disabled:text-muted disabled:hover:bg-surface">Reset</button>
        </div>
        {#if needsMotionPermission}
            <button onclick={askMotion} class="btn absolute top-3 right-3 h-8 px-3 text-xs">
                Enable motion controls
            </button>
        {/if}
    {/if}
</div>
