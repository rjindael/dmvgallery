<script>
    import { onMount } from "svelte"
    import { page } from "circus"
    import Plate from "../Plate.svelte"
    import { stateInfo } from "../../lib/plate.js"
    import {
        THREE, environment, fontsReady, plateMesh, reducedMotion, setupRenderer, webglAvailable,
    } from "../../lib/three-plate.js"

    let { text, code, year = null, era = null, stamp = null, height = "h-80" } = $props()

    let canvas = $state()
    let wrap = $state()
    let fallback = $state(false)
    let dragging = $state(false)
    let api = null

    let info = $derived({ ...stateInfo(page.props.stateMap, code), code })

    onMount(() => {
        if (!webglAvailable()) {
            fallback = true
            return
        }
        const renderer = setupRenderer(canvas, { preserve: true })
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
            plate = plateMesh(text, info, { stamp, year, era })
            pivot.add(plate)
        }

        let rx = 0, ry = -0.35, vx = 0, vy = 0
        // phone tilt is layered on top of the drag rotation instead of replacing it
        let tx = 0, ty = 0
        let lastX = 0, lastY = 0, idle = 0
        const still = reducedMotion()

        function down(e) {
            dragging = true
            lastX = e.clientX
            lastY = e.clientY
            canvas.setPointerCapture(e.pointerId)
        }
        function move(e) {
            const r = canvas.getBoundingClientRect()
            const nx = ((e.clientX - r.left) / r.width) * 2 - 1
            const ny = -((e.clientY - r.top) / r.height) * 2 + 1
            key.position.set(nx * 3, ny * 2, 3)
            if (!dragging) return
            vy = (e.clientX - lastX) * 0.008
            vx = (e.clientY - lastY) * 0.008
            ry += vy
            rx += vx
            lastX = e.clientX
            lastY = e.clientY
            idle = 0
        }
        function up(e) {
            dragging = false
            canvas.releasePointerCapture?.(e.pointerId)
        }
        function tilt(e) {
            if (e.beta == null) return
            tx = THREE.MathUtils.degToRad(Math.max(-30, Math.min(30, e.beta - 45))) * 0.6
            ty = THREE.MathUtils.degToRad(Math.max(-30, Math.min(30, e.gamma))) * 0.8
        }
        canvas.addEventListener("pointerdown", down)
        canvas.addEventListener("pointermove", move)
        canvas.addEventListener("pointerup", up)
        canvas.addEventListener("pointercancel", up)
        window.addEventListener("deviceorientation", tilt)

        function resize() {
            const { width, height } = wrap.getBoundingClientRect()
            renderer.setSize(width, height, false)
            camera.aspect = width / height
            // keep the whole plate in frame on narrow screens
            camera.position.z = camera.aspect < 1.6 ? 5 * (1.6 / camera.aspect) * 0.9 : 5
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
                if (idle > 2.5 && !still) {
                    // drift back to a gentle sway
                    ry += (Math.sin(t * 0.6) * 0.35 - ry) * 0.02
                    rx += (Math.sin(t * 0.4) * 0.12 - rx) * 0.02
                }
            }
            rx = Math.max(-1.2, Math.min(1.2, rx))
            pivot.rotation.set(rx + tx, ry + ty, 0)
            renderer.render(scene, camera)
        }

        build().then(() => alive && loop())

        api = { rebuild: build }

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
        text, code, stamp, year, era
        api?.rebuild()
    })

    // iOS only hands out motion events after the user says yes
    let needsMotionPermission = $state(
        typeof DeviceOrientationEvent !== "undefined" && typeof DeviceOrientationEvent.requestPermission === "function",
    )

    function askMotion() {
        DeviceOrientationEvent.requestPermission().finally(() => (needsMotionPermission = false))
    }

    export function snapshot() {
        return canvas?.toDataURL("image/png")
    }
</script>

<div bind:this={wrap} class="relative w-full {height}">
    {#if fallback}
        <div class="mx-auto flex h-full max-w-md items-center">
            <Plate {text} {code} {year} {era} {stamp} />
        </div>
    {:else}
        <canvas bind:this={canvas} class="h-full w-full touch-pan-y {dragging ? 'cursor-grabbing' : 'cursor-grab'}"
            aria-label="{text} plate in 3D, drag to rotate"></canvas>
        {#if needsMotionPermission}
            <button onclick={askMotion} class="absolute top-3 right-3 rounded-full bg-black/60 px-3 py-1 text-xs text-zinc-200">
                Tilt to look around
            </button>
        {/if}
    {/if}
</div>
