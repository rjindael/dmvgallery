<script>
    import { onMount } from "svelte"
    import { page, router } from "circus"
    import { stateInfo } from "../../lib/plate.js"
    import {
        THREE, environment, fontsReady, plateMesh, reducedMotion, setupRenderer, webglAvailable,
    } from "../../lib/three-plate.js"

    // a slow drift of plates behind the home page header
    let { plates = [] } = $props()

    let canvas = $state()
    let wrap = $state()
    let hovered = $state(null)

    onMount(() => {
        if (!webglAvailable() || !plates.length) return
        const renderer = setupRenderer(canvas)
        const scene = new THREE.Scene()
        scene.fog = new THREE.Fog(0x111114, 8, 22)
        const env = environment(renderer, scene)
        const camera = new THREE.PerspectiveCamera(45, 2, 0.1, 60)
        camera.position.set(0, 0, 9)
        scene.add(new THREE.AmbientLight(0xffffff, 0.4))
        const sun = new THREE.DirectionalLight(0xfff1d6, 1.6)
        sun.position.set(3, 4, 6)
        scene.add(sun)

        const still = reducedMotion()
        const items = []
        let alive = true

        fontsReady().then(() => {
            if (!alive) return
            plates.slice(0, 16).forEach((p, i) => {
                const state = { ...stateInfo(page.props.stateMap, p.state_code), code: p.state_code }
                const mesh = plateMesh(p.text, state, { scale: 2, bump: false, stamp: p.status, year: p.year })
                const angle = (i / 16) * Math.PI * 2
                const radius = 3.5 + (i % 4) * 1.4
                mesh.position.set(Math.cos(angle) * radius * 1.4, Math.sin(angle) * radius * 0.55, -((i * 7) % 11))
                mesh.rotation.set((Math.random() - 0.5) * 0.6, (Math.random() - 0.5) * 1.2, (Math.random() - 0.5) * 0.4)
                mesh.userData.plate = p
                mesh.userData.spin = (Math.random() - 0.5) * 0.25
                mesh.userData.bob = Math.random() * Math.PI * 2
                mesh.userData.base = mesh.position.clone()
                scene.add(mesh)
                items.push(mesh)
            })
        })

        const pointer = new THREE.Vector2(0, 0)
        const target = new THREE.Vector2(0, 0)
        const ray = new THREE.Raycaster()

        function move(e) {
            const r = canvas.getBoundingClientRect()
            pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1)
        }
        function pick() {
            ray.setFromCamera(pointer, camera)
            const hit = ray.intersectObjects(items, true)[0]
            let o = hit?.object
            while (o && !o.userData.plate) o = o.parent
            return o || null
        }
        function click() {
            const o = pick()
            if (o) router.visit(`/plates/${o.userData.plate.id}`)
        }
        canvas.addEventListener("pointermove", move)
        canvas.addEventListener("pointerdown", move)
        canvas.addEventListener("click", click)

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
            const t = clock.elapsedTime
            target.lerp(pointer, 0.04)
            camera.position.x = target.x * 1.2
            camera.position.y = target.y * 0.6
            camera.lookAt(0, 0, -4)
            for (const m of items) {
                if (!still) {
                    m.rotation.y += m.userData.spin * dt
                    m.position.y = m.userData.base.y + Math.sin(t * 0.7 + m.userData.bob) * 0.15
                }
            }
            const o = pick()
            if (o !== last) {
                last = o
                hovered = o?.userData.plate ?? null
                canvas.style.cursor = o ? "pointer" : ""
            }
            renderer.render(scene, camera)
        }
        loop()

        return () => {
            alive = false
            cancelAnimationFrame(frame)
            ro.disconnect()
            items.forEach(m => m.userData.dispose())
            env.dispose()
            renderer.dispose()
            renderer.forceContextLoss()
        }
    })
</script>

<div bind:this={wrap} class="absolute inset-0 overflow-hidden">
    <canvas bind:this={canvas} class="h-full w-full" aria-hidden="true"></canvas>
    {#if hovered}
        <div class="pointer-events-none absolute bottom-4 left-1/2 -translate-x-1/2 rounded-full bg-black/70 px-4 py-1.5 text-sm text-zinc-200 backdrop-blur">
            {hovered.text} · {hovered.state_code} · click to open
        </div>
    {/if}
</div>
