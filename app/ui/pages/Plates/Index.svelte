<script>
    import { untrack } from "svelte"
    import { page, router } from "circus"
    import PlateGrid from "../../components/PlateGrid.svelte"
    import Pagination from "../../components/Pagination.svelte"

    let { plates, filters, statuses, years } = $props()

    let f = $state(untrack(() => ({ ...filters })))
    let states = $derived(Object.values(page.props.stateMap).filter(s => s.count > 0))

    function apply(changes = {}) {
        Object.assign(f, changes)
        const data = { ...f, story: f.story ? 1 : "", year: f.year || "", sort: f.sort === "featured" ? "" : f.sort, page: "" }
        router.get("/plates", data, { preserveState: true, preserveScroll: true })
    }

    function href(p) {
        const u = new URL(page.url, "http://x")
        u.searchParams.set("page", p)
        return u.pathname + u.search
    }

    let timer
    function typed() {
        clearTimeout(timer)
        timer = setTimeout(() => apply(), 300)
    }

    const select = "rounded-md border border-white/10 bg-zinc-900 px-3 py-2 text-sm focus:border-amber-400/60 focus:outline-none"
</script>

<div class="mx-auto max-w-7xl px-4 py-10 sm:px-6">
    <div class="flex flex-wrap items-end justify-between gap-4">
        <div>
            <h1 class="font-plate text-4xl font-semibold text-white uppercase">Browse plates</h1>
            <p class="mt-1 text-zinc-400">{plates.total.toLocaleString()} plates{filters.q ? ` matching “${filters.q}”` : ""}</p>
        </div>
        <a href="/plates/random{f.story ? '?story=1' : ''}" class="rounded-md border border-white/10 px-3 py-2 text-sm hover:bg-white/10">🎲 Random plate</a>
    </div>

    <div class="mt-6 flex flex-wrap items-center gap-2">
        <input type="search" bind:value={f.q} oninput={typed} placeholder="Plate text, meaning, comment…" aria-label="Search"
            class="{select} w-full sm:w-72" />
        <select class={select} bind:value={f.state} onchange={() => apply()} aria-label="State">
            <option value="">All states</option>
            {#each states as s}<option value={s.code}>{s.name}</option>{/each}
        </select>
        <select class={select} bind:value={f.status} onchange={() => apply()} aria-label="Status">
            <option value="">Any status</option>
            {#each statuses.filter(s => s !== "unknown") as s}<option value={s}>{s[0].toUpperCase() + s.slice(1)}</option>{/each}
        </select>
        <select class={select} bind:value={f.year} onchange={() => apply()} aria-label="Year">
            <option value={0}>Any year</option>
            {#each years as y}<option value={y}>{y}</option>{/each}
        </select>
        <select class={select} bind:value={f.sort} onchange={() => apply()} aria-label="Sort">
            <option value="featured">Stories first</option>
            <option value="newest">Newest</option>
            <option value="oldest">Oldest</option>
            <option value="az">A → Z</option>
        </select>
        <label class="flex cursor-pointer items-center gap-2 rounded-md border border-white/10 px-3 py-2 text-sm">
            <input type="checkbox" bind:checked={f.story} onchange={() => apply()} class="accent-amber-400" />
            Only with a story
        </label>
        {#if filters.q || filters.state || filters.status || filters.year || filters.story}
            <button class="px-2 text-sm text-zinc-400 hover:text-white"
                onclick={() => apply({ q: "", state: "", status: "", year: 0, story: false })}>Clear</button>
        {/if}
    </div>

    <div class="mt-8">
        {#if plates.data.length}
            <PlateGrid plates={plates.data} />
        {:else}
            <div class="rounded-xl border border-dashed border-white/10 py-20 text-center text-zinc-400">
                Nothing on file. Either nobody's asked for that, or the DMV hasn't told us.
            </div>
        {/if}
    </div>

    <Pagination page={plates.page} last={plates.last_page} {href} />
</div>
