<script>
    import { onMount } from "svelte"
    import { page, router } from "circus"
    import { stateInfo } from "../../lib/plate.js"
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
        renderer.setClearColor(0x0b0b0e)
        const scene = new THREE.Scene()
        scene.fog = new THREE.Fog(0x0b0b0e, 6, 34)
        const env = environment(renderer, scene)
        const camera = new THREE.PerspectiveCamera(62, 2, 0.1, 80)
        camera.position.set(0, 0.2, 0)

        scene.add(new THREE.AmbientLight(0xffffff, 0.25))
        // fluorescent strip along the ceiling, very dmv
        const strip = new THREE.PointLight(0xe8f0ff, 30, 14, 1.6)
        scene.add(strip)

        const floor = new THREE.Mesh(
            new THREE.PlaneGeometry(HALF * 2, 400),
            new THREE.MeshStandardMaterial({ color: 0x1a1a1f, roughness: 0.25, metalness: 0.2 }),
        )
        floor.rotation.x = -Math.PI / 2
        floor.position.set(0, -3, -190)
        scene.add(floor)
        const structure = [floor]
        for (const side of [-1, 1]) {
            const wall = new THREE.Mesh(
                new THREE.PlaneGeometry(400, 9),
                new THREE.MeshStandardMaterial({ color: 0x2a2b31, roughness: 0.9 }),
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
            const mesh = plateMesh(p.text, state, { scale: 1.5, bump: false, stamp: p.status, year: p.year })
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

        let frame, last = null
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

            const o = pick()
            if (o !== last) {
                last?.position && (last.position.x = last.userData.restX)
                if (o) {
                    o.userData.restX ??= o.position.x
                    o.position.x = o.userData.restX - Math.sign(o.userData.restX) * 0.25
                }
                last = o
                hovered = o?.userData.plate ?? null
                canvas.style.cursor = o ? "pointer" : "grab"
            }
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
        <div class="pointer-events-none absolute top-4 left-4 rounded bg-black/60 px-3 py-1.5 font-mono text-xs text-zinc-400">
            {walked.toLocaleString()} ft walked · scroll, drag or arrow keys
        </div>
        {#if hovered}
            <div class="pointer-events-none absolute bottom-6 left-1/2 w-max max-w-[90%] -translate-x-1/2 rounded-xl bg-black/75 px-5 py-3 text-center backdrop-blur">
                <div class="font-plate text-2xl tracking-wider text-white">{hovered.text}</div>
                <div class="text-sm text-zinc-400">{stateInfo(page.props.stateMap, hovered.state_code).name} · {hovered.status}{hovered.year ? ` · ${hovered.year}` : ""}</div>
                {#if hovered.customer_meaning}<div class="mt-1 text-sm text-zinc-300">“{hovered.customer_meaning}”</div>{/if}
            </div>
        {/if}
    {:else}
        <div class="grid h-full place-items-center text-zinc-400">Your browser doesn't support WebGL, so no wall today.</div>
    {/if}
</div>
