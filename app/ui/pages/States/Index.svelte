<script>
    import { Link } from "circus"
    import TileMap from "../../components/TileMap.svelte"
    import Plate from "../../components/Plate.svelte"

    let { states } = $props()
    let withData = $derived(states.filter(s => s.plates > 0).sort((a, b) => b.plates - a.plates))
    let without = $derived(states.filter(s => !s.plates))
</script>

<div class="mx-auto max-w-7xl px-4 py-10 sm:px-6">
    <h1 class="font-plate text-4xl font-semibold text-white uppercase">States</h1>
    <p class="mt-1 max-w-2xl text-zinc-400">
        {withData.length} of 51 have records on file. The rest either haven't been asked, said no, or only handed over scans we can't read yet.
    </p>

    <div class="mt-8 max-w-4xl"><TileMap {states} /></div>

    <div class="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {#each withData as s (s.code)}
            <Link href="/states/{s.slug}" class="group rounded-xl border border-white/5 bg-white/[.03] p-4 transition hover:border-white/15">
                <div class="transition group-hover:-rotate-1"><Plate text={Intl.NumberFormat("en", { notation: "compact" }).format(s.plates)} code={s.code} /></div>
                <div class="mt-3 flex items-baseline justify-between">
                    <span class="font-medium text-zinc-100">{s.name}</span>
                    <span class="font-mono text-sm tabular-nums text-zinc-400">{s.plates.toLocaleString()}</span>
                </div>
                <div class="mt-1 text-xs text-zinc-500">
                    {[s.denied && `${s.denied.toLocaleString()} denied`, s.banned && `${s.banned.toLocaleString()} banned`, s.approved && `${s.approved.toLocaleString()} approved`, s.recalled && `${s.recalled} recalled`].filter(Boolean).join(" · ")}
                </div>
            </Link>
        {/each}
    </div>

    {#if without.length}
        <h2 class="mt-16 font-plate text-2xl font-semibold text-white uppercase">Still waiting on</h2>
        <div class="mt-4 flex flex-wrap gap-2">
            {#each without as s}
                <Link href="/states/{s.slug}" class="rounded-md border border-white/10 px-3 py-1.5 text-sm text-zinc-400 hover:text-white">{s.name}</Link>
            {/each}
        </div>
    {/if}
</div>
