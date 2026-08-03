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

    function share() {
        const url = window.location.href
        if (navigator.share) {
            navigator.share({ title: `${plate.text} · DMV Gallery`, url }).catch(() => {})
        } else {
            navigator.clipboard?.writeText(url)
            copied = true
            setTimeout(() => (copied = false), 1500)
        }
    }

    const VERDICT = {
        denied: "The DMV turned this one down.",
        approved: "Believe it or not, this got approved.",
        banned: "On the state's do-not-issue list.",
        recalled: "Issued, then taken back.",
        unknown: "The records don't say how this ended.",
    }
</script>

<div class="mx-auto max-w-6xl px-4 py-8 sm:px-6">
    <nav class="text-sm text-zinc-500">
        <Link href="/plates" class="hover:text-zinc-300">Plates</Link> /
        <Link href="/states/{plate.state.slug}" class="hover:text-zinc-300">{plate.state.name}</Link> /
        <span class="text-zinc-300">{plate.text}</span>
    </nav>

    <div class="mt-4 rounded-2xl border border-white/5 bg-gradient-to-b from-white/[.04] to-transparent">
        <Plate3D text={plate.text} code={plate.state_code} year={plate.year} era={design} stamp={plate.status} height="h-72 sm:h-96" />
        {#if designs.length > 1}
            <div class="flex flex-wrap justify-center gap-2 pb-3" role="group" aria-label="Plate design">
                {#each designs as d (d.slug)}
                    <button type="button" onclick={() => (picked = d.slug)} aria-pressed={design === d}
                        class="rounded-full border px-3 py-1 text-xs transition {design === d ? 'border-amber-300/60 bg-amber-300/10 text-amber-200' : 'border-white/10 text-zinc-400 hover:border-white/25 hover:text-zinc-200'}">
                        {d.name} <span class="text-zinc-500">{d.from}–{d.to ?? "now"}</span>
                    </button>
                {/each}
            </div>
        {/if}
        <p class="pb-4 text-center text-xs text-zinc-500">Drag to turn it over. Tilt your phone if you're on one.</p>
    </div>

    <div class="mt-8 grid gap-8 lg:grid-cols-[1fr_20rem]">
        <div class="space-y-6">
            <div class="flex flex-wrap items-center gap-3">
                <h1 class="font-plate text-5xl font-semibold tracking-wider text-white">{plate.text}</h1>
                <StatusBadge status={plate.status} />
            </div>
            <p class="text-lg text-zinc-300">{VERDICT[plate.status]}</p>

            {#if plate.customer_meaning}
                <div class="rounded-xl border border-white/5 bg-white/[.03] p-5">
                    <div class="text-xs tracking-widest text-zinc-500 uppercase">What the applicant said it means</div>
                    <p class="mt-2 text-xl text-zinc-100">“{plate.customer_meaning}”</p>
                </div>
            {/if}
            {#if plate.reviewer_comments}
                <div class="rounded-xl border border-amber-400/20 bg-amber-400/[.04] p-5">
                    <div class="text-xs tracking-widest text-amber-400/80 uppercase">What the reviewer wrote</div>
                    <p class="mt-2 text-xl text-zinc-100">“{plate.reviewer_comments}”</p>
                </div>
            {/if}
            {#if plate.reason}
                <div class="rounded-xl border border-white/5 bg-white/[.03] p-5">
                    <div class="text-xs tracking-widest text-zinc-500 uppercase">Reason on file{plate.reason_code ? ` (code ${plate.reason_code})` : ""}</div>
                    <p class="mt-2 text-lg text-zinc-200">{plate.reason}</p>
                </div>
            {/if}

            {#if crowd && (plate.status === "approved" || plate.status === "denied")}
                {@const pct = Math.round((crowd.denied / crowd.guesses) * 100)}
                <div class="rounded-xl border border-white/5 bg-white/[.03] p-5">
                    <div class="text-xs tracking-widest text-zinc-500 uppercase">What players said</div>
                    <div class="mt-3 flex h-3 overflow-hidden rounded-full bg-white/5">
                        <div class="bg-[#338ced]" style="width: {pct}%"></div>
                        <div class="ml-[2px] flex-1 bg-[#00a888]"></div>
                    </div>
                    <div class="mt-2 flex justify-between text-sm text-zinc-400">
                        <span>{pct}% would deny</span><span>{100 - pct}% would approve</span>
                    </div>
                    <p class="mt-1 text-xs text-zinc-500">{crowd.guesses.toLocaleString()} guesses</p>
                </div>
            {/if}
        </div>

        <aside class="space-y-4 text-sm">
            <div class="flex gap-2">
                {#if user}
                    <button onclick={() => router.post(`/plates/${plate.id}/favorite`, {}, { preserveScroll: true })}
                        class="flex-1 rounded-lg border px-3 py-2 {favorite ? 'border-amber-400 bg-amber-400/10 text-amber-300' : 'border-white/10 hover:bg-white/10'}">
                        {favorite ? "★ Saved" : "☆ Save"}
                    </button>
                {/if}
                <button onclick={share} class="flex-1 rounded-lg border border-white/10 px-3 py-2 hover:bg-white/10">{copied ? "Link copied" : "Share"}</button>
                <Link href="/check?q={encodeURIComponent(plate.text)}&state={plate.state_code}" class="flex-1 rounded-lg border border-white/10 px-3 py-2 text-center hover:bg-white/10">Check it</Link>
            </div>
            <dl class="divide-y divide-white/5 rounded-xl border border-white/5 bg-white/[.03]">
                <div class="flex justify-between gap-4 px-4 py-2.5"><dt class="text-zinc-500">State</dt><dd><Link href="/states/{plate.state.slug}" class="hover:underline">{plate.state.name}</Link></dd></div>
                {#if plate.year}<div class="flex justify-between gap-4 px-4 py-2.5"><dt class="text-zinc-500">Year</dt><dd>{plate.year}</dd></div>{/if}
                {#if plate.requested_on}<div class="flex justify-between gap-4 px-4 py-2.5"><dt class="text-zinc-500">Requested</dt><dd>{new Date(plate.requested_on + "T12:00:00").toLocaleDateString(undefined, { dateStyle: "medium" })}</dd></div>{/if}
                {#if plate.favorites_count}<div class="flex justify-between gap-4 px-4 py-2.5"><dt class="text-zinc-500">Saved by</dt><dd>{plate.favorites_count}</dd></div>{/if}
            </dl>
            {#if plate.source}
                <div class="rounded-xl border border-white/5 bg-white/[.03] p-4">
                    <div class="text-xs tracking-widest text-zinc-500 uppercase">Source</div>
                    <p class="mt-2 text-zinc-200">{plate.source.title}</p>
                    <p class="mt-1 text-zinc-500">{plate.source.provenance}</p>
                    <div class="mt-3 flex gap-3">
                        {#if plate.source.page_url}<a href={plate.source.page_url} class="text-amber-400 hover:underline" rel="noopener">Request</a>{/if}
                        {#if plate.source.url}<a href={plate.source.url} class="text-amber-400 hover:underline" rel="noopener">Original file</a>{/if}
                        <Link href="/sources#{plate.source.slug}" class="text-zinc-400 hover:underline">All sources</Link>
                    </div>
                </div>
            {/if}
        </aside>
    </div>

    {#if elsewhere.length}
        <section class="mt-16">
            <h2 class="font-plate text-2xl font-semibold text-white uppercase">Same plate, other files</h2>
            <p class="mt-1 text-zinc-400">The exact same letters show up {elsewhere.length === 24 ? "24+" : elsewhere.length} more times in our records.</p>
            <div class="mt-5"><PlateGrid plates={elsewhere} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6" story={false} /></div>
        </section>
    {/if}

    {#if similar.length}
        <section class="mt-16">
            <h2 class="font-plate text-2xl font-semibold text-white uppercase">Close calls</h2>
            <p class="mt-1 text-zinc-400">Plates that look a lot like this one.</p>
            <div class="mt-5"><PlateGrid plates={similar} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" /></div>
        </section>
    {/if}
</div>
