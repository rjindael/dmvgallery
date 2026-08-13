<script>
    import { Link } from "circus"
    import { RAMP } from "./charts/palette.js"

    // states: [{code, name, slug, tile_x, tile_y, plates, ...}]
    let { states = [], metric = "plates", selected = null } = $props()

    let max = $derived(Math.max(1, ...states.map(s => s[metric] || 0)))
    let hover = $state(null)

    function step(n) {
        if (!n) return -1
        const t = Math.log1p(n) / Math.log1p(max)
        return Math.min(RAMP.length - 1, Math.floor(t * RAMP.length))
    }
</script>

<div>
    <div class="grid grid-cols-12 gap-[3px]">
        {#each states as s (s.code)}
            {@const n = s[metric] || 0}
            {@const k = step(n)}
            <Link
                href="/states/{s.slug}"
                class="flex aspect-square items-center justify-center rounded-[2px] border text-[10px] font-medium no-underline sm:text-[13px]
                    {k < 0 ? 'na border-line text-[#8a8a8a]' : 'border-transparent'}
                    {selected === s.code ? 'outline-2 outline-offset-1 outline-heading' : ''} hover:outline-2 hover:outline-heading"
                style="grid-column: {s.tile_x + 1}; grid-row: {s.tile_y + 1}; {k >= 0 ? `background: ${RAMP[k]}; color: ${k >= 6 ? '#fff' : '#0e3d7e'}` : ''}"
                onmouseenter={() => (hover = s)}
                onmouseleave={() => (hover = null)}
                onfocus={() => (hover = s)}
                onblur={() => (hover = null)}
                aria-label="{s.name}: {n ? `${n.toLocaleString()} records` : 'N/A'}"
            >
                {s.code}
            </Link>
        {/each}
    </div>
    <div class="mt-3 flex min-h-6 flex-wrap items-center justify-between gap-x-6 gap-y-2 text-sm text-muted">
        <span>
            {#if hover}
                <strong class="font-medium text-heading">{hover.name}:</strong>
                {hover[metric] ? `${hover[metric].toLocaleString()} records` : "N/A"}{#if hover.first_year}, {hover.first_year}{hover.last_year !== hover.first_year ? `–${hover.last_year}` : ""}{/if}
            {:else}
                Select a state for details.
            {/if}
        </span>
        <span class="flex items-center gap-1 text-xs">
            Fewer
            {#each RAMP as c}<span class="h-2.5 w-2.5" style="background: {c}"></span>{/each}
            More
            <span class="na ml-3 inline-block h-2.5 w-2.5 border border-line"></span> N/A
        </span>
    </div>
</div>

<style>
    /* no records released: hatched, like an n/a cell */
    :global(.na) {
        background: repeating-linear-gradient(135deg, #fff 0 4px, #e2e2e2 4px 7px);
    }
</style>
