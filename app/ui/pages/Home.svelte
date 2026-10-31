<script>
    import { untrack } from "svelte"
    import { Link, page, router } from "circus"
    import Plate from "../components/Plate.svelte"
    import PlateGrid from "../components/PlateGrid.svelte"
    import TileMap from "../components/TileMap.svelte"
    import StatTile from "../components/StatTile.svelte"
    import StatusBadge from "../components/StatusBadge.svelte"
    import { plateText, stateInfo } from "../lib/plate.js"

    let { overview, states, featured: initial, fresh = [], stories = [], patterns = [] } = $props()

    // the random plate beside the map follows whichever state you hover
    let featured = $state(untrack(() => initial))
    let timer, ticket = 0
    function hoverState(s) {
        clearTimeout(timer)
        if (!s.plates || s.code === featured?.state_code) return
        const mine = ++ticket
        timer = setTimeout(async () => {
            try {
                const res = await fetch(`/api/plates/random?n=1&state=${s.code}`)
                const plate = (await res.json()).data[0]
                if (plate && mine === ticket) featured = plate
            } catch {}
        }, 150)
    }

    let q = $state("")
    let code = $state("")
    let withData = $derived(states.filter(s => s.plates > 0))
    let featuredState = $derived(featured ? stateInfo(page.props.stateMap, featured.state_code) : null)

    function search(e) {
        e.preventDefault()
        router.get("/plates", { q: q.trim(), state: code })
    }
</script>

<div class="page">
    <h1 class="title">Personalized License Plate Records</h1>
    <p class="lede">
        {overview.plates.toLocaleString()} personalized license plates that {overview.states} states rejected, banned or flagged for review,
        collected from public records requests.
    </p>

    <form onsubmit={search} class="mt-6 grid gap-3 sm:grid-cols-[1fr_14rem_auto]" role="search">
        <label class="label">
            Plate, explanation or reviewer comment
            <input bind:value={q} type="search" class="input w-full" placeholder="e.g. L8R G8R" />
        </label>
        <label class="label">
            State
            <select bind:value={code} class="input w-full">
                <option value="">All states</option>
                {#each withData as s}<option value={s.code}>{s.name}</option>{/each}
            </select>
        </label>
        <div class="flex items-end"><button class="btn btn-primary w-full sm:w-auto">Search records</button></div>
    </form>

    <section class="mt-8 grid grid-cols-2 gap-3 md:grid-cols-4" aria-label="Totals">
        <StatTile label="Records on file" value={overview.plates} />
        <StatTile label="Denied applications" value={overview.denied} />
        <StatTile label="Banned" value={overview.banned} />
        <StatTile label="Records with explanations" value={overview.stories} />
    </section>

    <div class="mt-8 grid gap-6 lg:grid-cols-[3fr_2fr]">
        <section class="panel">
            <div class="panel-head"><span>Records by State</span><Link href="/states">All states</Link></div>
            <div class="panel-body"><TileMap {states} onhover={hoverState} /></div>
        </section>

        {#if featured}
            <section class="panel">
                <div class="panel-head"><span>Random Plate</span><Link href="/plates/{featured.id}">Full record</Link></div>
                <div class="panel-body">
                    <div class="mx-auto max-w-xs"><Plate text={featured.text} code={featured.state_code} year={featured.year} /></div>
                    <table class="record mt-4">
                        <tbody>
                            <tr><th scope="row">Plate</th><td class="font-mono font-medium">{plateText(featured.text, featured.state_code)}</td></tr>
                            <tr><th scope="row">State</th><td>{featuredState.name}{featured.year ? `, ${featured.year}` : ""}</td></tr>
                            <tr><th scope="row">Status</th><td><StatusBadge status={featured.status} /></td></tr>
                            {#if featured.customer_meaning}<tr><th scope="row">Applicant said</th><td>{featured.customer_meaning}</td></tr>{/if}
                            {#if featured.reviewer_comments}<tr><th scope="row">Reviewer wrote</th><td>{featured.reviewer_comments}</td></tr>{/if}
                        </tbody>
                    </table>
                </div>
            </section>
        {/if}
    </div>

    {#if stories.length}
        <section class="mt-10">
            <div class="flex items-baseline justify-between gap-4">
                <h2 class="h2">Random Applications</h2>
                <Link href="/plates?story=1" class="link text-sm">View all</Link>
            </div>
            <PlateGrid plates={stories} cols="sm:grid-cols-2 lg:grid-cols-3" />
        </section>
    {/if}

    {#if patterns.length}
        <section class="mt-10">
            <h2 class="h2">Most Common Rejected Combinations</h2>
            <p class="-mt-1 mb-3 text-sm text-muted">The letters and numbers that turn up most often in denied and banned plates.</p>
            <div class="overflow-x-auto">
                <table class="table">
                    <thead><tr><th>Combination</th><th class="text-right">Records</th><th class="text-right">States</th></tr></thead>
                    <tbody>
                        {#each patterns as p}
                            <tr>
                                <td><Link href="/plates?q={encodeURIComponent(p.pat)}" class="link font-mono font-medium">{p.pat}</Link></td>
                                <td class="text-right">{p.plates.toLocaleString()}</td>
                                <td class="text-right">{p.states}</td>
                            </tr>
                        {/each}
                    </tbody>
                </table>
            </div>
        </section>
    {/if}

    {#if fresh.length}
        <section class="mt-10">
            <div class="flex items-baseline justify-between gap-4">
                <h2 class="h2">Random Plates</h2>
                <Link href="/wall" class="link text-sm">Open the gallery</Link>
            </div>
            <PlateGrid plates={fresh.slice(0, 8)} story={false} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
        </section>
    {/if}
</div>
