<script>
    import { Link, page, router } from "circus"
    import StatTile from "../components/StatTile.svelte"
    import TileMap from "../components/TileMap.svelte"
    import Bars from "../components/charts/Bars.svelte"
    import YearColumns from "../components/charts/YearColumns.svelte"
    import YearRecords from "../components/YearRecords.svelte"
    import { SERIES } from "../components/charts/palette.js"

    let { overview, states, years, reasons, patterns, everywhere, approval, approval_states = [], players, year_records = null } = $props()
    function pickYear(y) {
        router.get(location.pathname, y === year_records?.year ? {} : { year: y }, { only: ["year_records"], preserveState: true, preserveScroll: true, replace: true })
    }

    const stateName = c => page.props.stateMap[c]?.name ?? c
    function pickApproval(code) {
        router.get("/stats", { approval: code }, { only: ["approval"], preserveState: true, preserveScroll: true, replace: true })
    }

    let ranked = $derived(states.filter(s => s.plates).sort((a, b) => b.plates - a.plates))
</script>

<div class="page">
    <h1 class="title">Statistics</h1>
    <p class="lede">Total statistics for all records on file (from {overview.first_year}–{overview.last_year}).</p>

    <section class="mt-5 grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5" aria-label="Totals">
        <StatTile label="Records" value={overview.plates} />
        <StatTile label="States" value={overview.states} />
        <StatTile label="Releases" value={overview.sources} />
        <StatTile label="Denied" value={overview.denied} />
        <StatTile label="Banned" value={overview.banned} />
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
                    <YearColumns {years} selected={year_records?.year} onselect={pickYear} />
                    <p class="mt-2 text-xs text-muted">Click a year to see its records. Only records with a known year are counted. Big single-year spikes are states that released their whole list at once.</p>
                </div>
            </section>
        </div>
    </div>

    {#if year_records}
        <div class="mt-6"><YearRecords data={year_records} path="/stats" /></div>
    {/if}

    <div class="mt-6 grid gap-6 lg:grid-cols-2">
        <section class="panel">
            <div class="panel-head">Most Common Rejected Combinations</div>
            <div class="panel-body">
                <p class="mb-3 text-sm text-muted">How many denied or banned plates contain each combination.</p>
                <Bars rows={patterns.map(p => ({ label: p.pat, value: p.plates, href: `/plates?q=${encodeURIComponent(p.pat)}`, note: `In ${p.states} states` }))} color={SERIES[1]} />
            </div>
        </section>
        <div class="space-y-6">
            {#if approval_states.length}
                <section class="panel">
                    <div class="panel-head">
                        <span>Approval Rate by Reason</span>
                        <select class="h-7 border border-white/40 bg-band px-1.5 text-sm font-normal text-white" aria-label="State"
                            value={approval.state} onchange={e => pickApproval(e.currentTarget.value)}>
                            {#each approval_states as c}<option value={c}>{stateName(c)}</option>{/each}
                        </select>
                    </div>
                    <div class="panel-body">
                        <p class="mb-3 text-sm text-muted">Share of reviewed applications that were approved.</p>
                        {#if approval.rows.length}
                            <Bars rows={approval.rows.map(a => ({ label: a.reason || `Code ${a.reason_code}`, value: Number(a.approved_pct), note: `${a.plates.toLocaleString()} reviewed` }))}
                                color={SERIES[2]} format={v => v.toFixed(1)} unit="%" />
                        {:else}
                            <p class="text-sm">Not enough reviewed applications from {stateName(approval.state)}.</p>
                        {/if}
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
            <h2 class="h2">Rejected in the Most States</h2>
            <div class="overflow-x-auto">
                <table class="table">
                    <thead><tr><th>Plate</th><th class="text-right">States</th><th>Where</th></tr></thead>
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
            <h2 class="h2">Review Game</h2>
            <p>
                {players.players.toLocaleString()} people have made {players.guesses.toLocaleString()} calls and matched the state
                {players.accuracy}% of the time. <Link href="/play" class="link">Try it yourself</Link>.
            </p>
        </section>
    {/if}
</div>
