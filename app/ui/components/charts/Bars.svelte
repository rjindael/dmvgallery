<script>
    // horizontal bars, one series. rows: [{label, value, href?, note?}]
    import { Link } from "circus"
    import { SERIES } from "./palette.js"

    let { rows = [], color = SERIES[0], format = v => v.toLocaleString(), unit = "" } = $props()

    let max = $derived(Math.max(1, ...rows.map(r => r.value)))
    let hover = $state(null)

    const row = "grid grid-cols-[minmax(6rem,11rem)_1fr_auto] items-center gap-3 rounded px-1 py-1 text-sm"
</script>

{#snippet bar(r, i)}
    <span class="truncate text-zinc-300" title={r.label}>{r.label}</span>
    <span class="relative h-3">
        <span class="absolute inset-y-0 left-0 rounded-r-[4px] transition-[width] duration-500"
            style="width: max(2px, {(r.value / max) * 100}%); background: {color}; opacity: {hover === null || hover === i ? 1 : 0.45}"></span>
    </span>
    <span class="w-16 text-right font-mono text-xs tabular-nums text-zinc-400">{format(r.value)}{unit}</span>
{/snippet}

<div class="space-y-1.5">
    {#each rows as r, i (r.label)}
        <div role="presentation" onmouseenter={() => (hover = i)} onmouseleave={() => (hover = null)}>
            {#if r.href}
                <Link href={r.href} class="{row} hover:bg-white/5">{@render bar(r, i)}</Link>
            {:else}
                <div class={row}>{@render bar(r, i)}</div>
            {/if}
            {#if hover === i && r.note}
                <div class="pl-1 text-xs text-zinc-500">{r.note}</div>
            {/if}
        </div>
    {/each}
</div>
