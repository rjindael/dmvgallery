<script>
    import { Link, page, router } from "circus"
    import Plate3D from "../../components/three/Plate3D.svelte"
    import PlateGrid from "../../components/PlateGrid.svelte"
    import StatusBadge from "../../components/StatusBadge.svelte"
    import { eraFor, eras } from "../../lib/plate-styles.js"

    let { plate, crowd, favorite, similar = [], elsewhere = [] } = $props()
    let user = $derived(page.props.auth?.user)
    let copied = $state(false)
    let designs = $derived(eras(plate.state_code))
    let picked = $state(null)
    let design = $derived(eraFor(plate.state_code, plate.year, picked))

    let agency = $derived(page.props.stateMap[plate.state_code]?.agency ?? `${plate.state.name} motor vehicle agency`)
    let outcome = $derived.by(() => {
        switch (plate.status) {
            case "denied": return `The ${agency} denied this application.`
            case "banned": return `This configuration is on the ${agency}'s list of plates that may not be issued.`
            case "recalled": return `The ${agency} issued this plate and later recalled it.`
            case "approved": return `The ${agency} reviewed this application and approved it.`
            default: return `The records released by the ${agency} do not state the outcome of this application.`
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
        <Link href="/plates">Records</Link> › <Link href="/states/{plate.state.slug}">{plate.state.name}</Link> › <span>{plate.text}</span>
    </nav>

    <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
        <h1 class="title font-mono font-medium tracking-wide">{plate.text}</h1>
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
                <Plate3D text={plate.text} code={plate.state_code} year={plate.year} era={design} height="h-64 sm:h-80" />
                <div class="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-white px-4 py-2.5 text-sm">
                    {#if designs.length > 1}
                        <label class="flex items-center gap-2 text-muted">
                            Plate design
                            <select class="input h-8 text-sm" value={design.slug} onchange={e => (picked = e.currentTarget.value)}>
                                {#each designs as d (d.slug)}<option value={d.slug}>{d.name} ({d.from}–{d.to ?? "present"})</option>{/each}
                            </select>
                        </label>
                    {:else if design}
                        <span class="text-muted">Plate design: {design.name} ({design.from}–{design.to ?? "present"})</span>
                    {:else}
                        <span class="text-muted">Plate design not yet available for {plate.state.name}.</span>
                    {/if}
                    <span class="text-muted">Drag to rotate. Ctrl + scroll or pinch to zoom; Shift + drag to pan.</span>
                </div>
            </section>

            <section class="panel">
                <div class="panel-head">Record Details</div>
                <div class="panel-body">
                    <table class="record">
                        <tbody>
                            <tr><th scope="row">Plate configuration</th><td class="font-mono font-medium">{plate.text}</td></tr>
                            <tr><th scope="row">State</th><td><Link href="/states/{plate.state.slug}" class="link">{plate.state.name}</Link></td></tr>
                            <tr><th scope="row">Status</th><td><StatusBadge status={plate.status} /></td></tr>
                            <tr><th scope="row">Applicant statement</th><td>{plate.customer_meaning || "Not on file"}</td></tr>
                            <tr><th scope="row">Reviewer comment</th><td>{plate.reviewer_comments || "Not on file"}</td></tr>
                            <tr><th scope="row">Reason</th><td>{plate.reason ? `${plate.reason}${plate.reason_code ? ` (code ${plate.reason_code})` : ""}` : "Not on file"}</td></tr>
                            <tr><th scope="row">Date of application</th><td>{plate.requested_on ? date(plate.requested_on) : plate.year ? plate.year : "Not on file"}</td></tr>
                        </tbody>
                    </table>
                </div>
            </section>

            {#if crowd && (plate.status === "approved" || plate.status === "denied")}
                {@const pct = Math.round((crowd.denied / crowd.guesses) * 100)}
                <section class="panel">
                    <div class="panel-head">Review Exercise Results</div>
                    <div class="panel-body">
                        <div class="flex h-3 overflow-hidden bg-soft" role="img" aria-label="{pct}% would deny, {100 - pct}% would approve">
                            <div class="bg-[#257de0]" style="width: {pct}%"></div>
                            <div class="ml-[2px] flex-1 bg-[#00b894]"></div>
                        </div>
                        <div class="mt-2 flex justify-between text-sm">
                            <span><span class="mr-1.5 inline-block size-2.5 bg-[#257de0]"></span>Deny: {pct}%</span>
                            <span><span class="mr-1.5 inline-block size-2.5 bg-[#00b894]"></span>Approve: {100 - pct}%</span>
                        </div>
                        <p class="mt-1 text-sm text-muted">Based on {crowd.guesses.toLocaleString()} responses.</p>
                    </div>
                </section>
            {/if}
        </div>

        <aside class="space-y-6 text-sm">
            <div class="grid gap-2">
                {#if user}
                    <button onclick={() => router.post(`/plates/${plate.id}/favorite`, {}, { preserveScroll: true })}
                        class="btn {favorite ? 'btn-primary' : ''}" aria-pressed={favorite}>
                        {favorite ? "Saved" : "Save this record"}
                    </button>
                {/if}
                <button onclick={share} class="btn">{copied ? "Link copied" : "Share link"}</button>
                <Link href="/check?q={encodeURIComponent(plate.text)}&state={plate.state_code}" class="btn">Look up similar configurations</Link>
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

    {#if elsewhere.length}
        <section class="mt-10">
            <h2 class="h2">Other Records With This Configuration</h2>
            <p class="-mt-1 mb-3 text-sm text-muted">
                The same characters appear in {elsewhere.length === 24 ? "at least 24" : elsewhere.length} other {elsewhere.length === 1 ? "record" : "records"}.
            </p>
            <PlateGrid plates={elsewhere} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" story={false} />
        </section>
    {/if}

    {#if similar.length}
        <section class="mt-10">
            <h2 class="h2">Similar Configurations</h2>
            <PlateGrid plates={similar} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
        </section>
    {/if}
</div>
