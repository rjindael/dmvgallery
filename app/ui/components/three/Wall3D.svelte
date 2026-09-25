<script>
    import { onMount } from "svelte"
    import { page, router } from "circus"
    import { plateText, STATUS, stateInfo } from "../../lib/plate.js"
    import {
        PH, PW, THREE, environment, fontsReady, plateMesh, setupRenderer, webglAvailable,
    } from "../../lib/three-plate.js"

    // a corridor lined with plates. scroll, drag or use the arrow keys to walk
    let { plates = [] } = $props()

    let canvas = $state()
    let wrap = $state()
    let hovered = $state(null)
    let supported = $state(true)
    let walked = $state(0)

    const ROWS = 3
    const SPACING = PW + 0.5
    const HALF = 4.2

    onMount(() => {
        if (!webglAvailable()) {
            supported = false
            return
        }
        const renderer = setupRenderer(canvas, { alpha: false })
        renderer.setClearColor(0xe4e6e9)
        const scene = new THREE.Scene()
        scene.fog = new THREE.Fog(0xe4e6e9, 8, 38)
        const env = environment(renderer, scene)
        const camera = new THREE.PerspectiveCamera(62, 2, 0.1, 80)
        camera.position.set(0, 0.2, 0)

        scene.add(new THREE.AmbientLight(0xffffff, 0.7))
        // fluorescent strip along the ceiling, like a dmv office
        const strip = new THREE.PointLight(0xe8f0ff, 30, 14, 1.6)
        scene.add(strip)

        const floor = new THREE.Mesh(
            new THREE.PlaneGeometry(HALF * 2, 400),
            new THREE.MeshStandardMaterial({ color: 0xb9bcc0, roughness: 0.45, metalness: 0.05 }),
        )
        floor.rotation.x = -Math.PI / 2
        floor.position.set(0, -3, -190)
        scene.add(floor)
        const structure = [floor]
        for (const side of [-1, 1]) {
            const wall = new THREE.Mesh(
                new THREE.PlaneGeometry(400, 9),
                new THREE.MeshStandardMaterial({ color: 0xeeeeea, roughness: 0.9 }),
            )
            wall.rotation.y = side * -Math.PI / 2
            wall.position.set(side * (HALF + 0.08), 0.5, -190)
            scene.add(wall)
            structure.push(wall)
        }

        const queue = [...plates]
        const slots = []
        const perSide = 12
        let loading = false
        let alive = true

        async function more() {
            if (loading) return
            loading = true
            try {
                const res = await fetch("/api/plates/random?n=64")
                const body = await res.json()
                queue.push(...body.data)
            } finally {
                loading = false
            }
        }

        function next() {
            if (queue.length < 20) more()
            return queue.shift() || plates[Math.floor(Math.random() * plates.length)]
        }

        function place(slot, z) {
            const p = next()
            if (!p) return
            if (slot.mesh) {
                scene.remove(slot.mesh)
                slot.mesh.userData.dispose()
            }
            const state = { ...stateInfo(page.props.stateMap, p.state_code), code: p.state_code }
            const mesh = plateMesh(p.text, state, { scale: 1.5, bump: false, year: p.year })
            mesh.userData.plate = p
            mesh.position.set(slot.side * (HALF - 0.05), (slot.row - 1) * (PH + 0.45), z)
            mesh.rotation.y = -slot.side * Math.PI / 2
            scene.add(mesh)
            slot.mesh = mesh
            slot.z = z
        }

        fontsReady().then(() => {
            if (!alive) return
            for (let i = 0; i < perSide; i++) {
                for (const side of [-1, 1]) {
                    for (let row = 0; row < ROWS; row++) {
                        const slot = { side, row, i, mesh: null, z: 0 }
                        slots.push(slot)
                        place(slot, -2 - i * SPACING - (side > 0 ? SPACING / 2 : 0))
                    }
                }
            }
        })

        let z = 0, vz = 0, look = 0
        const keys = new Set()
        const span = perSide * SPACING

        function wheel(e) {
            e.preventDefault()
            vz -= e.deltaY * 0.0018
        }
        let dragY = null, dragX = null
        function down(e) {
            dragY = e.clientY
            dragX = e.clientX
        }
        function moveDrag(e) {
            const r = canvas.getBoundingClientRect()
            pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1)
            if (dragY === null) return
            vz -= (dragY - e.clientY) * 0.004
            look += (e.clientX - dragX) * 0.002
            dragY = e.clientY
            dragX = e.clientX
        }
        function upDrag() {
            dragY = dragX = null
        }
        function keydown(e) {
            if (e.target.closest?.("input, textarea, select, [contenteditable]")) return
            if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "w", "s", "a", "d"].includes(e.key)) {
                keys.add(e.key)
                e.preventDefault()
            }
        }
        function keyup(e) {
            keys.delete(e.key)
        }

        const pointer = new THREE.Vector2(9, 9)
        const ray = new THREE.Raycaster()
        let downAt = 0
        function pick() {
            ray.setFromCamera(pointer, camera)
            const hit = ray.intersectObjects(slots.map(s => s.mesh).filter(Boolean), true)[0]
            let o = hit?.object
            while (o && !o.userData.plate) o = o.parent
            return hit && hit.distance < 14 ? o : null
        }
        function pointerdown(e) {
            downAt = performance.now()
            // taps never fire a pointermove, so aim from where the finger landed
            const r = canvas.getBoundingClientRect()
            pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1)
            down(e)
        }
        function click() {
            if (performance.now() - downAt > 250) return
            const o = pick()
            if (o) router.visit(`/plates/${o.userData.plate.id}`)
        }

        canvas.addEventListener("wheel", wheel, { passive: false })
        canvas.addEventListener("pointerdown", pointerdown)
        canvas.addEventListener("click", click)
        window.addEventListener("pointermove", moveDrag)
        window.addEventListener("pointerup", upDrag)
        window.addEventListener("keydown", keydown)
        window.addEventListener("keyup", keyup)

        function resize() {
            const { width, height } = wrap.getBoundingClientRect()
            renderer.setSize(width, height, false)
            camera.aspect = width / height
            camera.updateProjectionMatrix()
        }
        const ro = new ResizeObserver(resize)
        ro.observe(wrap)
        resize()

        let frame, last = null, since = 0
        // the inspection light
        const spot = new THREE.PointLight(0xfff4e0, 0, 4, 1.5)
        scene.add(spot)
        const clock = new THREE.Clock()
        function loop() {
            frame = requestAnimationFrame(loop)
            const dt = Math.min(clock.getDelta(), 0.05)
            if (keys.has("ArrowUp") || keys.has("w")) vz -= 12 * dt
            if (keys.has("ArrowDown") || keys.has("s")) vz += 12 * dt
            if (keys.has("ArrowLeft") || keys.has("a")) look += 1.5 * dt
            if (keys.has("ArrowRight") || keys.has("d")) look -= 1.5 * dt
            vz *= 0.9
            z += vz
            z = Math.min(z, 0)
            look *= 0.97
            look = Math.max(-1.2, Math.min(1.2, look))
            camera.position.z = z
            camera.rotation.y = look
            strip.position.set(0, 3, z - 5)
            walked = Math.round(-z)

            // recycle plates that fell behind the camera to the far end
            for (const s of slots) {
                if (s.mesh && s.z > z + 3) place(s, s.z - span)
            }

            const o = Math.abs(vz) > 0.02 ? null : pick()
            if (o !== last) {
                last = o
                since = 0
                hovered = o?.userData.plate ?? null
                canvas.style.cursor = o ? "pointer" : "grab"
            }
            since += dt

            // inspecting: after a moment on one plate it comes off the wall, turns to you and gets a light on it
            const inspecting = o && since > 0.25 ? o : null
            for (const s of slots) {
                const m = s.mesh
                if (!m) continue
                m.userData.restX ??= m.position.x
                m.userData.restRot ??= m.rotation.y
                const on = m === inspecting
                const side = Math.sign(m.userData.restX)
                const k = 1 - Math.exp(-dt * 7)
                m.position.x += ((on ? m.userData.restX - side * 0.6 : m.userData.restX) - m.position.x) * k
                m.rotation.y += ((on ? m.userData.restRot + side * 0.55 : m.userData.restRot) - m.rotation.y) * k
                const sc = m.scale.x + ((on ? 1.12 : 1) - m.scale.x) * k
                m.scale.setScalar(sc)
            }
            if (inspecting) {
                const t = inspecting.position
                const aim = Math.atan2(-(t.x - camera.position.x), -(t.z - camera.position.z))
                look += (aim * 0.85 - look) * (1 - Math.exp(-dt * 3))
                spot.position.set(t.x * 0.4, t.y + 0.8, t.z + 1.6)
            }
            spot.intensity += ((inspecting ? 9 : 0) - spot.intensity) * (1 - Math.exp(-dt * 6))
            renderer.render(scene, camera)
        }
        loop()

        return () => {
            alive = false
            cancelAnimationFrame(frame)
            ro.disconnect()
            window.removeEventListener("pointermove", moveDrag)
            window.removeEventListener("pointerup", upDrag)
            window.removeEventListener("keydown", keydown)
            window.removeEventListener("keyup", keyup)
            slots.forEach(s => s.mesh?.userData.dispose())
            structure.forEach(m => {
                m.geometry.dispose()
                m.material.dispose()
            })
            env.dispose()
            renderer.dispose()
            renderer.forceContextLoss()
        }
    })
</script>

<div bind:this={wrap} class="relative h-full w-full overflow-hidden">
    {#if supported}
        <canvas bind:this={canvas} class="h-full w-full touch-none" aria-label="A corridor of plates. Scroll or use the arrow keys to walk."></canvas>
        <div class="pointer-events-none absolute top-3 left-3 border border-line bg-surface/95 px-3 py-1.5 text-xs text-muted">
            {walked.toLocaleString()} ft · scroll, drag or use the arrow keys to move
        </div>
        {#if hovered}
            <div class="pointer-events-none absolute bottom-4 left-1/2 w-max max-w-[90%] -translate-x-1/2 overflow-hidden border border-band/45 bg-surface text-left shadow-md">
                <div class="bg-band px-3 py-1 font-mono text-sm font-bold text-white">{plateText(hovered.text, hovered.state_code)}</div>
                <div class="px-3 py-2 text-sm">
                    <div class="text-ink">{stateInfo(page.props.stateMap, hovered.state_code).name}{hovered.year ? `, ${hovered.year}` : ""} · {(STATUS[hovered.status] ?? STATUS.unknown).label}</div>
                    {#if hovered.customer_meaning}<div class="mt-1 text-muted">Applicant: {hovered.customer_meaning}</div>{/if}
                </div>
            </div>
        {/if}
    {:else}
        <div class="grid h-full place-items-center text-muted">Your browser doesn't support WebGL, so the 3D gallery can't load.</div>
    {/if}
</div>
