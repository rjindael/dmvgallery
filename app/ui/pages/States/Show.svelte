<script>
    import { Link, page, router } from "circus"
    import Plate from "../../components/Plate.svelte"
    import PlateGrid from "../../components/PlateGrid.svelte"
    import Pagination from "../../components/Pagination.svelte"
    import StatTile from "../../components/StatTile.svelte"
    import YearColumns from "../../components/charts/YearColumns.svelte"
    import Bars from "../../components/charts/Bars.svelte"
    import YearRecords from "../../components/YearRecords.svelte"
    import { eras } from "../../lib/plate-styles.js"

    let { state, sources, missing = null, years = [], reasons = [], stories = [], plates = null, year_records = null } = $props()
    function pickYear(y) {
        router.get(location.pathname, y === year_records?.year ? {} : { year: y }, { only: ["year_records"], preserveState: true, preserveScroll: true, replace: true })
    }
    let agency = $derived(page.props.stateMap[state.code]?.agency)
    let designs = $derived(eras(state.code))
</script>

<div class="page">
    <nav class="crumbs" aria-label="Breadcrumb"><Link href="/states">Map</Link> › <span>{state.name}</span></nav>

    <div class="grid items-start gap-6 lg:grid-cols-[1fr_20rem]">
        <div>
            <h1 class="title">{state.name}</h1>
            {#if agency}<p class="text-muted">Issuing agency: {agency}</p>{/if}
            {#if state.plates}
                <p class="mt-3">
                    {state.plates.toLocaleString()} records on file{state.first_year ? (state.last_year !== state.first_year ? ` from ${state.first_year} to ${state.last_year}` : ` from ${state.first_year}`) : ""}.
                </p>
                <div class="mt-4 flex flex-wrap gap-2">
                    <Link href="/plates?state={state.code}" class="btn btn-primary">Search {state.name} records</Link>
                    <Link href="/check?state={state.code}" class="btn">Lookup</Link>
                </div>
            {:else}
                <p class="mt-3">No records are on file for {state.name}.</p>
                {#if missing}<p class="mt-2 text-muted">{missing}</p>{/if}
                <p class="mt-2 text-muted">
                    If you've gotten records from {state.name}, you can
                    <a href="https://github.com/rjindael/dmvgallery/issues" class="link">send them in on GitHub</a>.
                </p>
            {/if}
        </div>
        {#if designs.length}
            <figure>
                <Plate text={stories[0]?.text ?? plates?.data[0]?.text ?? state.code} code={state.code} year={stories[0]?.year ?? plates?.data[0]?.year} />
            </figure>
        {/if}
    </div>

    {#if state.plates}
        <div class="mt-6 grid items-start gap-6 lg:grid-cols-[14rem_1fr]">
            <!-- only the outcomes this state actually has records for -->
            <section class="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-1" aria-label="Totals">
                {#each [["Denied", state.denied], ["Banned", state.banned], ["Approved after review", state.approved], ["Recalled", state.recalled]].filter(([, n]) => n) as [label, n]}
                    <StatTile {label} value={n} />
                {/each}
            </section>
            <div class="grid items-start gap-6 {years.length > 1 && reasons.length ? 'xl:grid-cols-2' : ''}">
                {#if years.length > 1}
                    <section class="panel">
                        <div class="panel-head">Records by Year</div>
                        <div class="panel-body">
                            <YearColumns {years} selected={year_records?.year} onselect={pickYear} />
                            <p class="mt-2 text-xs text-muted">Click to view details.</p>
                        </div>
                    </section>
                {/if}
                {#if reasons.length}
                    <section class="panel">
                        <div class="panel-head">Reasons Given</div>
                        <div class="panel-body">
                            <Bars rows={reasons.map(r => ({ label: r.reason, value: r.plates, href: `/plates?state=${state.code}&q=${encodeURIComponent(r.reason)}` }))} />
                        </div>
                    </section>
                {/if}
            </div>
        </div>

        {#if year_records}
            <div class="mt-6"><YearRecords data={year_records} path="/states/{state.slug}" /></div>
        {/if}

        {#if stories.length}
            <section class="mt-10">
                <h2 class="h2">Plates with Explanations</h2>
                <PlateGrid plates={stories} cols="sm:grid-cols-2 lg:grid-cols-3" />
            </section>
        {/if}

        {#if plates?.total}
            <section class="mt-10" id="all-plates">
                <div class="flex items-baseline justify-between gap-4">
                    <h2 class="h2">All {state.name} Plates</h2>
                    <Link href="/plates?state={state.code}" class="link text-sm">Search and filter</Link>
                </div>
                <p class="-mt-1 mb-3 text-sm text-muted">Alphabetical. Showing {plates.from.toLocaleString()}–{plates.to.toLocaleString()} of {plates.total.toLocaleString()}.</p>
                <PlateGrid plates={plates.data} story={false} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
                <Pagination paginator={plates} only={["plates"]} />
            </section>
        {/if}
    {/if}

    {#if sources.length}
        <section class="mt-10">
            <h2 class="h2">Sources</h2>
            <div class="overflow-x-auto">
                <table class="table">
                    <thead><tr><th>Release</th><th>From</th><th class="text-right">Records</th></tr></thead>
                    <tbody>
                        {#each sources as s}
                            <tr>
                                <td><Link href="/sources#{s.slug}" class="link">{s.title}</Link></td>
                                <td class="text-muted">{s.provenance}</td>
                                <td class="text-right">{s.rows_count.toLocaleString()}</td>
                            </tr>
                        {/each}
                    </tbody>
                </table>
            </div>
        </section>
    {/if}
</div>
