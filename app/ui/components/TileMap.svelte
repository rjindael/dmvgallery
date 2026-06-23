<script>
    import { Link } from "circus"

    // states: [{code, name, slug, tile_x, tile_y, plates, ...}]
    let { states = [], metric = "plates", selected = null } = $props()

    // one-hue sequential ramp, dark end near the surface
    const RAMP = ["#0e3d7e", "#0f4a96", "#1757ac", "#1b64be", "#2370cd", "#257de0", "#338ced", "#519ced", "#6aabf1", "#84b9f3"]

    let max = $derived(Math.max(1, ...states.map(s => s[metric] || 0)))
    let hover = $state(null)

    function fill(n) {
        if (!n) return "transparent"
        const t = Math.log1p(n) / Math.log1p(max)
        return RAMP[Math.min(RAMP.length - 1, Math.floor(t * RAMP.length))]
    }
</script>

<div class="relative">
    <div class="grid grid-cols-12 gap-1 sm:gap-1.5">
        {#each states as s (s.code)}
            {@const n = s[metric] || 0}
            <Link
                href="/states/{s.slug}"
                class="relative flex aspect-square flex-col items-center justify-center rounded-md border text-[10px] font-bold transition sm:text-sm
                    {n ? 'border-transparent text-white' : 'border-white/10 text-zinc-500'}
                    {selected === s.code ? 'ring-2 ring-amber-400' : ''} hover:scale-110 hover:z-10"
                style="grid-column: {s.tile_x + 1}; grid-row: {s.tile_y + 1}; background: {fill(n)}"
                onmouseenter={() => (hover = s)}
                onmouseleave={() => (hover = null)}
                onfocus={() => (hover = s)}
                onblur={() => (hover = null)}
                aria-label="{s.name}: {n.toLocaleString()} plates"
            >
                {s.code}
            </Link>
        {/each}
    </div>
    <div class="mt-3 flex min-h-6 items-center justify-between gap-4 text-xs text-zinc-400">
        <span>
            {#if hover}
                <strong class="text-zinc-100">{hover.name}</strong>
                {(hover[metric] || 0).toLocaleString()} plates
                {#if hover.first_year}· {hover.first_year}{hover.last_year !== hover.first_year ? `–${hover.last_year}` : ""}{/if}
            {:else}
                Hover a state
            {/if}
        </span>
        <span class="flex items-center gap-1">
            fewer
            {#each RAMP as c}<span class="h-2 w-3" style="background: {c}"></span>{/each}
            more
            <span class="ml-2 inline-block h-2 w-3 border border-white/20"></span> no data yet
        </span>
    </div>
</div>
