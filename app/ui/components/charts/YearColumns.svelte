<script>
    // stacked columns per year, by status
    import { STATUS_SERIES } from "./palette.js"

    let { years = [], series = STATUS_SERIES, selected = null, onselect = null } = $props()

    let present = $derived(series.filter(s => years.some(y => (y[s.key] ?? 0) > 0)))
    let max = $derived(Math.max(1, ...years.map(y => present.reduce((a, s) => a + (y[s.key] || 0), 0))))
    let hover = $state(null)
    let table = $state(false)

    const H = 180
    function ticks(m) {
        const step = Math.pow(10, Math.floor(Math.log10(m)))
        const nice = m / step > 5 ? step * 2 : m / step > 2 ? step : step / 2
        const out = []
        for (let v = 0; v <= m; v += nice) out.push(v)
        return out
    }
</script>

<div>
    <div class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted">
        {#each present as s}
            <span class="flex items-center gap-1.5"><span class="size-2.5" style="background: {s.color}"></span>{s.label}</span>
        {/each}
        <button class="ml-auto text-link hover:underline" onclick={() => (table = !table)}>
            {table ? "Show chart" : "Show table"}
        </button>
    </div>

    {#if table}
        <div class="overflow-x-auto">
            <table class="table">
                <thead><tr><th>Year</th>{#each present as s}<th class="text-right">{s.label}</th>{/each}</tr></thead>
                <tbody>
                    {#each years as y}
                        <tr><td>{y.year}</td>{#each present as s}<td class="text-right tabular-nums">{(y[s.key] || 0).toLocaleString()}</td>{/each}</tr>
                    {/each}
                </tbody>
            </table>
        </div>
    {:else}
        <div class="relative">
            <div class="flex">
                <div class="relative w-10 shrink-0" style="height: {H}px">
                    {#each ticks(max) as t}
                        <span class="absolute right-2 -translate-y-1/2 text-[11px] text-muted tabular-nums" style="bottom: {(t / max) * H}px">
                            {t >= 1000 ? `${t / 1000}k` : t}
                        </span>
                    {/each}
                </div>
                <div class="relative flex flex-1 items-end gap-[2px]" style="height: {H}px">
                    {#each ticks(max) as t}
                        <div class="pointer-events-none absolute inset-x-0 border-t border-soft" style="bottom: {(t / max) * H}px"></div>
                    {/each}
                    {#each years as y, i (y.year)}
                        <button class="relative flex h-full flex-1 flex-col-reverse items-stretch gap-[2px] focus:outline-none {onselect ? 'cursor-pointer' : ''} {selected === y.year ? 'outline-2 outline-offset-1 outline-heading' : ''}"
                            onclick={() => onselect?.(y.year)} aria-pressed={onselect ? selected === y.year : null}
                            onmouseenter={() => (hover = i)} onmouseleave={() => (hover = null)} onfocus={() => (hover = i)} onblur={() => (hover = null)}
                            aria-label="{y.year}: {present.map(s => `${y[s.key] || 0} ${s.label}`).join(', ')}">
                            {#each present as s, j}
                                {@const v = y[s.key] || 0}
                                {#if v}
                                    <span class="block"
                                        style="height: {(v / max) * H}px; background: {s.color}; opacity: {hover === null || hover === i ? 1 : 0.5}"></span>
                                {/if}
                            {/each}
                        </button>
                    {/each}
                </div>
            </div>
            <div class="ml-10 flex gap-[2px] pt-1">
                {#each years as y, i}
                    <span class="flex-1 text-center text-[11px] text-muted">{i % Math.ceil(years.length / 8) === 0 ? y.year : ""}</span>
                {/each}
            </div>
            {#if hover !== null}
                {@const y = years[hover]}
                <div class="pointer-events-none absolute top-0 z-10 border border-line bg-surface px-3 py-2 text-xs shadow-md"
                    style="left: clamp(0px, calc({((hover + 0.5) / years.length) * 100}% - 4rem), calc(100% - 10rem))">
                    <div class="mb-1 font-medium text-heading">{y.year}</div>
                    {#each present as s}
                        <div class="flex items-center justify-between gap-4 text-ink">
                            <span class="flex items-center gap-1.5"><span class="size-2" style="background: {s.color}"></span>{s.label}</span>
                            <span class="tabular-nums">{(y[s.key] || 0).toLocaleString()}</span>
                        </div>
                    {/each}
                </div>
            {/if}
        </div>
    {/if}
</div>
