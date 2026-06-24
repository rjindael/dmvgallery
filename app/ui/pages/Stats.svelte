<script>
    import { Link, page } from "circus"
    import StatTile from "../components/StatTile.svelte"
    import TileMap from "../components/TileMap.svelte"
    import Bars from "../components/charts/Bars.svelte"
    import YearColumns from "../components/charts/YearColumns.svelte"
    import { SERIES } from "../components/charts/palette.js"

    let { overview, states, years, reasons, patterns, everywhere, approval, players } = $props()

    let ranked = $derived(states.filter(s => s.plates).sort((a, b) => b.plates - a.plates))
</script>

<div class="mx-auto max-w-7xl space-y-14 px-4 py-10 sm:px-6">
    <div>
        <h1 class="font-plate text-4xl font-semibold text-white uppercase">Stats</h1>
        <p class="mt-1 text-zinc-400">Everything on file, counted.</p>
    </div>

    <section class="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
        <StatTile label="Plates" value={overview.plates} />
        <StatTile label="States" value={overview.states} />
        <StatTile label="Sources" value={overview.sources} />
        <StatTile label="Denied" value={overview.denied} />
        <StatTile label="Banned" value={overview.banned} />
        <StatTile label="Years" value="{overview.first_year}–{overview.last_year}" />
    </section>

    <div class="grid gap-12 lg:grid-cols-2">
        <section>
            <h2 class="mb-4 font-plate text-2xl font-semibold text-white uppercase">Plates by state</h2>
            <Bars rows={ranked.map(s => ({ label: s.name, value: s.plates, href: `/states/${s.slug}` }))} />
        </section>
        <section>
            <h2 class="mb-4 font-plate text-2xl font-semibold text-white uppercase">Where they are</h2>
            <TileMap {states} />
            <h2 class="mt-12 mb-4 font-plate text-2xl font-semibold text-white uppercase">Over time</h2>
            <YearColumns {years} />
            <p class="mt-2 text-xs text-zinc-500">Only plates with a known year. Big spikes are years where a state handed over its whole list at once.</p>
        </section>
    </div>

    <div class="grid gap-12 lg:grid-cols-2">
        <section>
            <h2 class="mb-1 font-plate text-2xl font-semibold text-white uppercase">Repeat offenders</h2>
            <p class="mb-4 text-sm text-zinc-400">How many rejected or banned plates contain each string.</p>
            <Bars rows={patterns.map(p => ({ label: p.pat, value: p.plates, href: `/plates?q=${encodeURIComponent(p.pat)}`, note: `in ${p.states} states` }))} color={SERIES[1]} />
        </section>
        <section>
            {#if approval.length}
                <h2 class="mb-1 font-plate text-2xl font-semibold text-white uppercase">How often California says yes</h2>
                <p class="mb-4 text-sm text-zinc-400">Applications flagged for review, by the reason they were flagged, and the share the committee approved anyway.</p>
                <Bars rows={approval.map(a => ({ label: a.reason || `Code ${a.reason_code}`, value: Number(a.approved_pct), note: `${a.plates.toLocaleString()} reviewed` }))}
                    color={SERIES[2]} format={v => v.toFixed(1)} unit="%" />
            {/if}
            {#if reasons.length}
                <h2 class="mt-12 mb-4 font-plate text-2xl font-semibold text-white uppercase">Reasons on file</h2>
                <Bars rows={reasons.map(r => ({ label: r.reason, value: r.plates, href: `/plates?q=${encodeURIComponent(r.reason)}` }))} />
            {/if}
        </section>
    </div>

    {#if everywhere.length}
        <section>
            <h2 class="mb-1 font-plate text-2xl font-semibold text-white uppercase">Rejected coast to coast</h2>
            <p class="mb-5 text-sm text-zinc-400">Plates turned down or banned in the most states.</p>
            <div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {#each everywhere as e}
                    <Link href="/plates?q={encodeURIComponent(e.normalized)}" class="flex items-center justify-between gap-3 rounded-lg border border-white/5 bg-white/[.03] px-4 py-2.5 hover:border-white/15">
                        <span class="font-plate text-xl tracking-wider text-white">{e.text}</span>
                        <span class="text-right text-xs text-zinc-400">{e.states} states<br /><span class="text-zinc-500">{e.codes.join(" ")}</span></span>
                    </Link>
                {/each}
            </div>
        </section>
    {/if}

    {#if players?.guesses}
        <section class="rounded-xl border border-white/5 bg-white/[.03] p-6">
            <h2 class="font-plate text-2xl font-semibold text-white uppercase">The game</h2>
            <p class="mt-2 text-zinc-300">
                {players.players.toLocaleString()} players have made {players.guesses.toLocaleString()} calls, and gotten {players.accuracy}% right.
                <Link href="/play" class="text-amber-400 hover:underline">Can you beat that?</Link>
            </p>
        </section>
    {/if}
</div>
