<script>
    import { Link } from "circus"
    import StatTile from "../components/StatTile.svelte"
    import TileMap from "../components/TileMap.svelte"
    import Bars from "../components/charts/Bars.svelte"
    import YearColumns from "../components/charts/YearColumns.svelte"
    import { SERIES } from "../components/charts/palette.js"

    let { overview, states, years, reasons, patterns, everywhere, approval, players } = $props()

    let ranked = $derived(states.filter(s => s.plates).sort((a, b) => b.plates - a.plates))
</script>

<div class="page">
    <h1 class="title">Statistics</h1>
    <p class="lede">Totals for all records on file.</p>

    <section class="mt-5 grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6" aria-label="Totals">
        <StatTile label="Records" value={overview.plates} />
        <StatTile label="States" value={overview.states} />
        <StatTile label="Source releases" value={overview.sources} />
        <StatTile label="Denied" value={overview.denied} />
        <StatTile label="Do not issue" value={overview.banned} />
        <StatTile label="Years covered" value="{overview.first_year}–{overview.last_year}" />
    </section>

    <div class="mt-8 grid gap-6 lg:grid-cols-2">
        <section class="panel">
            <div class="panel-head">Records by State</div>
            <div class="panel-body">
                <Bars rows={ranked.map(s => ({ label: s.name, value: s.plates, href: `/states/${s.slug}` }))} />
            </div>
        </section>
        <div class="space-y-6">
            <section class="panel">
                <div class="panel-head">Map</div>
                <div class="panel-body"><TileMap {states} /></div>
            </section>
            <section class="panel">
                <div class="panel-head">Records by Year</div>
                <div class="panel-body">
                    <YearColumns {years} />
                    <p class="mt-2 text-xs text-muted">Includes only records with a known year. Large single-year totals reflect states that released a complete list at once.</p>
                </div>
            </section>
        </div>
    </div>

    <div class="mt-6 grid gap-6 lg:grid-cols-2">
        <section class="panel">
            <div class="panel-head">Most Frequently Restricted Strings</div>
            <div class="panel-body">
                <p class="mb-3 text-sm text-muted">Number of denied or do-not-issue records containing each string.</p>
                <Bars rows={patterns.map(p => ({ label: p.pat, value: p.plates, href: `/plates?q=${encodeURIComponent(p.pat)}`, note: `Found in ${p.states} states` }))} color={SERIES[1]} />
            </div>
        </section>
        <div class="space-y-6">
            {#if approval.length}
                <section class="panel">
                    <div class="panel-head">California Approval Rate by Review Reason</div>
                    <div class="panel-body">
                        <p class="mb-3 text-sm text-muted">Share of applications flagged for review that the California review committee approved, by the reason they were flagged.</p>
                        <Bars rows={approval.map(a => ({ label: a.reason || `Code ${a.reason_code}`, value: Number(a.approved_pct), note: `${a.plates.toLocaleString()} reviewed` }))}
                            color={SERIES[2]} format={v => v.toFixed(1)} unit="%" />
                    </div>
                </section>
            {/if}
            {#if reasons.length}
                <section class="panel">
                    <div class="panel-head">Reasons on File</div>
                    <div class="panel-body">
                        <Bars rows={reasons.map(r => ({ label: r.reason, value: r.plates, href: `/plates?q=${encodeURIComponent(r.reason)}` }))} />
                    </div>
                </section>
            {/if}
        </div>
    </div>

    {#if everywhere.length}
        <section class="mt-8">
            <h2 class="h2">Configurations Restricted in the Most States</h2>
            <div class="overflow-x-auto">
                <table class="table">
                    <thead><tr><th>Configuration</th><th class="text-right">States</th><th>Where</th></tr></thead>
                    <tbody>
                        {#each everywhere as e}
                            <tr>
                                <td><Link href="/plates?q={encodeURIComponent(e.normalized)}" class="link font-mono font-medium">{e.text}</Link></td>
                                <td class="text-right">{e.states}</td>
                                <td class="text-muted">{e.codes.join(", ")}</td>
                            </tr>
                        {/each}
                    </tbody>
                </table>
            </div>
        </section>
    {/if}

    {#if players?.guesses}
        <section class="mt-8">
            <h2 class="h2">Review Exercise</h2>
            <p>
                {players.players.toLocaleString()} participants have submitted {players.guesses.toLocaleString()} decisions. {players.accuracy}% matched
                the agency's decision. <Link href="/play" class="link">Take the review exercise</Link>.
            </p>
        </section>
    {/if}
</div>
