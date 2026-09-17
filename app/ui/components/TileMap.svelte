<script>
    import { untrack } from "svelte"
    import { Link } from "circus"
    import { RAMP } from "./charts/palette.js"
    import { theme } from "../lib/theme.svelte.js"
    import Plate from "./Plate.svelte"
    import { plateText } from "../lib/plate.js"
    import StatusBadge from "./StatusBadge.svelte"

    // states: [{code, name, slug, tile_x, tile_y, plates, ...}]
    let { states = [], metric = "plates", selected = null, arrange = false } = $props()

    let max = $derived(Math.max(1, ...states.map(s => s[metric] || 0)))
    let hover = $state(null)
    // low counts sit closest to the background in either theme
    let ramp = $derived(theme.dark ? [...RAMP].reverse() : RAMP)
    const ink = c => (RAMP.indexOf(c) >= 6 ? "#fff" : "#0e3d7e")

    // hovering a state shows one of its records, a different one each time
    let sample = $state(null)
    let wrapEl = $state()
    let timer, ticket = 0
    function enter(e, s) {
        hover = s
        clearTimeout(timer)
        if (!s[metric]) {
            sample = null
            return
        }
        const tile = e.currentTarget.getBoundingClientRect(), box = wrapEl.getBoundingClientRect()
        const at = { x: tile.left + tile.width / 2 - box.left, y: tile.top - box.top, w: box.width }
        const mine = ++ticket
        timer = setTimeout(async () => {
            try {
                const res = await fetch(`/api/plates/random?n=1&state=${s.code}`)
                const plate = (await res.json()).data[0]
                if (mine === ticket && plate) sample = { ...at, plate }
            } catch {}
        }, 120)
    }
    function leave() {
        hover = null
        sample = null
        ticket++
        clearTimeout(timer)
    }

    function step(n) {
        if (!n) return -1
        const t = Math.log1p(n) / Math.log1p(max)
        return Math.min(RAMP.length - 1, Math.floor(t * RAMP.length))
    }

    // arrange mode: drag tiles around, then copy the grid into app/data/tiles.py
    const SAVED = "tile-layout"
    let pos = $state(untrack(() => {
        const base = Object.fromEntries(states.map(s => [s.code, [s.tile_x, s.tile_y]]))
        if (!arrange) return base
        try {
            return { ...base, ...JSON.parse(localStorage.getItem(SAVED) || "{}") }
        } catch {
            return base
        }
    }))
    let cols = $derived(Math.max(...Object.values(pos).map(p => p[0])) + 1 + (arrange ? 1 : 0))
    let rows = $derived(Math.max(...Object.values(pos).map(p => p[1])) + 1 + (arrange ? 1 : 0))
    let grid = $state()
    let drag = $state(null)
    let copied = $state(false)

    let text = $derived.by(() => {
        const lines = Array.from({ length: rows }, () => Array(cols).fill("  "))
        for (const [code, [x, y]] of Object.entries(pos)) lines[y][x] = code
        return lines.map(l => l.join(" ").trimEnd()).join("\n").replace(/\n+$/, "")
    })

    function cellAt(e) {
        const r = grid.getBoundingClientRect()
        const x = Math.floor(((e.clientX - r.left) / r.width) * cols)
        const y = Math.floor(((e.clientY - r.top) / r.height) * rows)
        return x >= 0 && y >= 0 && x < cols && y < rows ? [x, y] : null
    }

    function pick(e, code) {
        if (!arrange) return
        e.preventDefault()
        drag = code
        grid.setPointerCapture(e.pointerId)
    }

    function drop(e) {
        if (!drag) return
        const cell = cellAt(e)
        if (cell) {
            const other = Object.keys(pos).find(c => pos[c][0] === cell[0] && pos[c][1] === cell[1])
            if (other && other !== drag) pos[other] = pos[drag]
            pos[drag] = cell
            try {
                localStorage.setItem(SAVED, JSON.stringify(pos))
            } catch {}
        }
        drag = null
    }

    function copy() {
        navigator.clipboard?.writeText(text)
        copied = true
        setTimeout(() => (copied = false), 1500)
    }

    function resetLayout() {
        try {
            localStorage.removeItem(SAVED)
        } catch {}
        for (const s of states) pos[s.code] = [s.tile_x, s.tile_y]
    }
</script>

<div class="relative" bind:this={wrapEl}>
    <div bind:this={grid} class="grid gap-[3px] {arrange ? 'touch-none select-none' : ''}"
        style="grid-template-columns: repeat({cols}, minmax(0, 1fr)); grid-template-rows: repeat({rows}, auto)"
        onpointerup={drop} role={arrange ? "application" : null}>
        {#if arrange}
            {#each Array(cols * rows) as _, i}
                <div class="aspect-square border border-dashed border-soft" style="grid-column: {(i % cols) + 1}; grid-row: {Math.floor(i / cols) + 1}"></div>
            {/each}
        {/if}
        {#each states as s (s.code)}
            {@const n = s[metric] || 0}
            {@const k = step(n)}
            {@const at = pos[s.code]}
            {@const cls = `flex aspect-square items-center justify-center border text-[10px] font-medium no-underline sm:text-[13px]
                ${k < 0 ? "na border-line text-muted" : "border-transparent"}
                ${selected === s.code ? "outline-2 outline-offset-1 outline-heading" : ""} hover:outline-2 hover:outline-heading`}
            {@const style = `grid-column: ${at[0] + 1}; grid-row: ${at[1] + 1}; ${k >= 0 ? `background: ${ramp[k]}; color: ${ink(ramp[k])}` : ""}`}
            {#if arrange}
                <div class="{cls} cursor-grab {drag === s.code ? 'opacity-40' : ''}" {style} onpointerdown={e => pick(e, s.code)} role="button" tabindex="-1"
                    aria-label="Move {s.name}">{s.code}</div>
            {:else}
                <Link href="/states/{s.slug}" class={cls} {style}
                    onmouseenter={e => enter(e, s)} onmouseleave={leave} onfocus={e => enter(e, s)} onblur={leave}
                    aria-label="{s.name}: {n ? `${n.toLocaleString()} records` : 'N/A'}">{s.code}</Link>
            {/if}
        {/each}
    </div>

    {#if sample && !arrange}
        <div class="pointer-events-none absolute z-20 w-52 -translate-x-1/2 -translate-y-full border border-line bg-surface p-2 shadow-lg"
            style="left: clamp(6.5rem, {sample.x}px, {sample.w}px - 6.5rem); top: {sample.y - 6}px">
            <Plate text={sample.plate.text} code={sample.plate.state_code} year={sample.plate.year} />
            <div class="mt-1.5 flex items-center justify-between gap-2">
                <span class="truncate font-mono text-sm font-medium text-heading">{plateText(sample.plate.text, sample.plate.state_code)}</span>
                <StatusBadge status={sample.plate.status} />
            </div>
            {#if sample.plate.customer_meaning}<p class="mt-1 line-clamp-2 text-xs text-muted">Applicant: {sample.plate.customer_meaning}</p>{/if}
        </div>
    {/if}

    {#if arrange}
        <div class="mt-3 space-y-2 text-sm">
            <p class="text-muted">Drag a tile onto any cell. Dropping it on another state swaps the two. Paste the grid into app/data/tiles.py when it looks right.</p>
            <textarea readonly class="input h-auto w-full py-2 font-mono text-xs leading-tight" rows={rows + 1}>{text}</textarea>
            <div class="flex gap-2">
                <button type="button" class="btn btn-primary" onclick={copy}>{copied ? "Copied" : "Copy grid"}</button>
                <button type="button" class="btn" onclick={resetLayout}>Reset</button>
            </div>
        </div>
    {:else}
        <div class="mt-3 flex min-h-6 flex-wrap items-center justify-between gap-x-6 gap-y-2 text-sm text-muted">
            <span>
                {#if hover}
                    <strong class="font-medium text-heading">{hover.name}:</strong>
                    {hover[metric] ? `${hover[metric].toLocaleString()} records` : "N/A"}{#if hover.first_year}, {hover.first_year}{hover.last_year !== hover.first_year ? `–${hover.last_year}` : ""}{/if}
                {:else}
                    Hover over a state for details.
                {/if}
            </span>
            <span class="flex items-center gap-1 text-xs">
                Fewer
                {#each ramp as c}<span class="h-2.5 w-2.5" style="background: {c}"></span>{/each}
                More
                <span class="na ml-3 inline-block h-2.5 w-2.5 border border-line"></span> N/A
            </span>
        </div>
    {/if}
</div>

<style>
    /* no records released: hatched, like an n/a cell */
    :global(.na) {
        background: repeating-linear-gradient(135deg, var(--color-surface) 0 4px, var(--color-hatch) 4px 7px);
    }
</style>
