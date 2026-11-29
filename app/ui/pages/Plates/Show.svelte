<script>
    import { Link, page, router } from "circus"
    import Plate from "../../components/Plate.svelte"
    import PlateGrid from "../../components/PlateGrid.svelte"
    import StatusBadge from "../../components/StatusBadge.svelte"
    import Pagination from "../../components/Pagination.svelte"
    import { eraFor, eras } from "../../lib/plate-styles.js"
    import { drawPlate, fontsReady, plateText } from "../../lib/plate.js"

    let { plate, crowd, favorite, similar = [], elsewhere = null } = $props()
    let user = $derived(page.props.auth?.user)
    let copied = $state(false)
    let designs = $derived(eras(plate.state_code))
    // the picker lists each design period once; picking one redraws the plate on it
    let pickedSlug = $state(null)
    let design = $derived(eraFor(plate.state_code, plate.year, pickedSlug))
    const span = d => `${d.from}–${d.to ?? "present"}`

    // 2d or 3d, remembered between visits
    let view = $state((() => {
        try {
            return localStorage.getItem("plate-view") === "3d" ? "3d" : "2d"
        } catch {
            return "2d"
        }
    })())
    function setView(v) {
        view = v
        try {
            localStorage.setItem("plate-view", v)
        } catch {}
    }
    let viewer = $state()
    // three.js only loads once someone switches to 3d
    let Plate3D = $derived(view === "3d" ? import("../../components/three/Plate3D.svelte") : null)
    async function download() {
        let url
        if (view === "3d") {
            url = viewer?.snapshot()
        } else {
            await fontsReady()
            url = drawPlate(document.createElement("canvas"), plate.text, { code: plate.state_code }, { era: design, scale: 4 }).toDataURL("image/png")
        }
        if (!url) return
        const a = document.createElement("a")
        a.href = url
        a.download = `${plate.text.replace(/[^A-Za-z0-9]+/g, "_")}-${plate.state_code}.png`
        a.click()
    }

    let agency = $derived(page.props.stateMap[plate.state_code]?.agency ?? `${plate.state.name} motor vehicle agency`)
    let outcome = $derived.by(() => {
        switch (plate.status) {
            case "denied": return `The ${agency} denied this application.`
            case "banned": return `This configuration is on the ${agency}'s list of plates that may not be issued.`
            case "recalled": return `The ${agency} issued this plate and later recalled it.`
            case "approved": return `The ${agency} reviewed this application and approved it.`
            default: return `The ${agency}'s records don't say how this application turned out.`
        }
    })

    function share() {
        const url = window.location.href
        if (navigator.share) {
            navigator.share({ title: `${plate.text} (${plate.state.name})`, url }).catch(() => {})
        } else {
            navigator.clipboard?.writeText(url)
            copied = true
            setTimeout(() => (copied = false), 1500)
        }
    }

    const date = d => new Date(d + "T12:00:00").toLocaleDateString(undefined, { dateStyle: "long" })
</script>

<div class="page">
    <nav class="crumbs" aria-label="Breadcrumb">
        <Link href="/plates">Browse</Link> › <Link href="/states/{plate.state.slug}">{plate.state.name}</Link> › <span class="font-mono">{plateText(plate.text, plate.state_code)}</span>
    </nav>

    <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
        <h1 class="title font-mono font-medium tracking-wide">{plateText(plate.text, plate.state_code)}</h1>
        <StatusBadge status={plate.status} />
    </div>
    <p class="mt-1 text-lg">
        {outcome}
        {#if plate.status === "denied" || plate.status === "banned" || plate.status === "recalled"}
            {plate.reason ? `Reason on file: ${plate.reason.replace(/\.$/, "")}.` : "No reason is on file."}
        {/if}
    </p>

    <div class="mt-6 grid gap-6 lg:grid-cols-[1fr_22rem]">
        <div class="space-y-6">
            <section class="box bg-wash">
                {#if view === "3d"}
                    {#await Plate3D}
                        <div class="h-64 sm:h-80"></div>
                    {:then mod}
                        {@const Viewer = mod.default}
                        <Viewer bind:this={viewer} text={plate.text} code={plate.state_code} year={plate.year} era={design} height="h-64 sm:h-80" />
                    {/await}
                {:else}
                    <div class="mx-auto max-w-xl p-4 sm:p-8"><Plate text={plate.text} code={plate.state_code} year={plate.year} era={design} /></div>
                {/if}
                <div class="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-surface px-4 py-2.5 text-sm">
                    <div class="flex" role="group" aria-label="View">
                        {#each [["2d", "2D"], ["3d", "3D"]] as [v, label], i}
                            <button type="button" onclick={() => setView(v)} aria-pressed={view === v}
                                class="h-8 border px-3 {i ? '-ml-px' : ''} {view === v ? 'border-link bg-link text-on-link' : 'border-line text-link hover:border-link'}">{label}</button>
                        {/each}
                    </div>
                    {#if designs.length > 1}
                        <label class="flex items-center gap-2 text-muted">
                            Plate year
                            <select class="input h-8 text-sm" value={design.slug} onchange={e => (pickedSlug = e.currentTarget.value)}>
                                {#each designs as d (d.slug)}<option value={d.slug}>{span(d)}</option>{/each}
                            </select>
                        </label>
                    {/if}
                    <button type="button" onclick={download} class="text-link hover:underline">Download PNG</button>
                </div>
            </section>

            <section class="panel">
                <div class="panel-head">Record Details</div>
                <div class="panel-body">
                    <table class="record">
                        <tbody>
                            <tr><th scope="row">Plate</th><td class="font-mono font-medium">{plateText(plate.text, plate.state_code)}</td></tr>
                            <tr><th scope="row">State</th><td><Link href="/states/{plate.state.slug}" class="link">{plate.state.name}</Link></td></tr>
                            <tr><th scope="row">Status</th><td><StatusBadge status={plate.status} /></td></tr>
                            <tr><th scope="row">Applicant said</th><td>{plate.customer_meaning || "Not on file"}</td></tr>
                            <tr><th scope="row">Reviewer wrote</th><td>{plate.reviewer_comments || "Not on file"}</td></tr>
                            <tr><th scope="row">Reason</th><td>{plate.reason ? `${plate.reason}${plate.reason_code ? ` (code ${plate.reason_code})` : ""}` : "Not on file"}</td></tr>
                            <tr><th scope="row">Applied</th><td>{plate.requested_on ? date(plate.requested_on) : plate.year ? plate.year : "Not on file"}</td></tr>
                        </tbody>
                    </table>
                </div>
            </section>

            {#if crowd && (plate.status === "approved" || plate.status === "denied")}
                {@const pct = Math.round((crowd.denied / crowd.guesses) * 100)}
                <section class="panel">
                    <div class="panel-head">What Players Decided</div>
                    <div class="panel-body">
                        <div class="flex h-3 overflow-hidden bg-soft" role="img" aria-label="{pct}% would deny, {100 - pct}% would approve">
                            <div class="bg-series-1" style="width: {pct}%"></div>
                            <div class="ml-[2px] flex-1 bg-series-3"></div>
                        </div>
                        <div class="mt-2 flex justify-between text-sm">
                            <span><span class="mr-1.5 inline-block size-2.5 bg-series-1"></span>Deny: {pct}%</span>
                            <span><span class="mr-1.5 inline-block size-2.5 bg-series-3"></span>Approve: {100 - pct}%</span>
                        </div>
                        <p class="mt-1 text-sm text-muted">From {crowd.guesses.toLocaleString()} votes in the review game.</p>
                    </div>
                </section>
            {/if}
        </div>

        <aside class="space-y-6 text-sm">
            <div class="grid gap-2">
                {#if user}
                    <button onclick={() => router.post(`/plates/${plate.id}/favorite`, {}, { preserveScroll: true })}
                        class="btn {favorite ? 'btn-primary' : ''}" aria-pressed={favorite}>
                        {favorite ? "Saved" : "Save"}
                    </button>
                {/if}
                <button onclick={share} class="btn">{copied ? "Link copied" : "Share link"}</button>
                <Link href="/check?q={encodeURIComponent(plate.text)}&state={plate.state_code}" class="btn">Check similar plates</Link>
            </div>

            {#if plate.source}
                <section class="panel">
                    <div class="panel-head">Source</div>
                    <div class="panel-body space-y-2">
                        <p class="font-medium text-heading">{plate.source.title}</p>
                        <p class="text-muted">{plate.source.provenance}</p>
                        <ul class="space-y-1">
                            {#if plate.source.page_url}<li><a href={plate.source.page_url} class="link" rel="noopener">Records request</a></li>{/if}
                            {#if plate.source.url}<li><a href={plate.source.url} class="link" rel="noopener">Original file</a></li>{/if}
                            <li><Link href="/sources#{plate.source.slug}" class="link">All sources</Link></li>
                        </ul>
                    </div>
                </section>
            {/if}

            {#if plate.favorites_count}
                <p class="text-muted">Saved by {plate.favorites_count.toLocaleString()} {plate.favorites_count === 1 ? "user" : "users"}.</p>
            {/if}
        </aside>
    </div>

    {#if elsewhere?.total}
        <section class="mt-10">
            <h2 class="h2">Same Plate, Other Records</h2>
            <p class="-mt-1 mb-3 text-sm text-muted">
                These exact letters show up in {elsewhere.total.toLocaleString()} other {elsewhere.total === 1 ? "record" : "records"}.
            </p>
            <PlateGrid plates={elsewhere.data} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" story={false} />
            <Pagination paginator={elsewhere} param="others" only={["elsewhere"]} />
        </section>
    {/if}

    {#if similar.length}
        <section class="mt-10">
            <h2 class="h2">Similar Plates</h2>
            <PlateGrid plates={similar} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
        </section>
    {/if}
</div>
