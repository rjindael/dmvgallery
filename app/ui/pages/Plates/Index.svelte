<script>
    import { untrack } from "svelte"
    import { page, router } from "circus"
    import PlateGrid from "../../components/PlateGrid.svelte"
    import Pagination from "../../components/Pagination.svelte"
    import { STATUS } from "../../lib/plate.js"

    let { plates, filters, statuses, years } = $props()

    let f = $state(untrack(() => ({ ...filters })))
    // on phones the less used filters fold away
    let more = $state(untrack(() => !!(filters.status || filters.year || (filters.sort && filters.sort !== "mixed"))))
    let states = $derived(Object.values(page.props.stateMap).filter(s => s.count > 0))

    function apply(changes = {}) {
        Object.assign(f, changes)
        const data = { ...f, story: f.story ? 1 : "", year: f.year || "", sort: f.sort === "mixed" ? "" : f.sort, page: "" }
        router.get("/plates", data, { preserveState: true, preserveScroll: true })
    }


    let timer
    function typed() {
        clearTimeout(timer)
        timer = setTimeout(() => apply(), 300)
    }
</script>

<div class="page">
    <div class="flex flex-wrap items-end justify-between gap-4">
        <h1 class="title">Browse</h1>
        <a href="/plates/random{f.story ? '?story=1' : ''}" class="btn">Random plate</a>
    </div>

    <div class="mt-5 grid gap-3 border border-line bg-wash p-4 sm:grid-cols-2 lg:grid-cols-[2fr_1fr_1fr_1fr_1fr]">
        <label class="label">
            Search
            <input type="search" bind:value={f.q} oninput={typed} placeholder="Plate, explanation or comment" class="input w-full" />
        </label>
        <label class="label">
            State
            <select class="input w-full" bind:value={f.state} onchange={() => apply()}>
                <option value="">All states</option>
                {#each states as s}<option value={s.code}>{s.name}</option>{/each}
            </select>
        </label>
        <label class="label {more ? '' : 'max-sm:hidden'}">
            Status
            <select class="input w-full" bind:value={f.status} onchange={() => apply()}>
                <option value="">All</option>
                {#each statuses.filter(s => s !== "unknown") as s}<option value={s}>{STATUS[s]?.label ?? s}</option>{/each}
            </select>
        </label>
        <label class="label {more ? '' : 'max-sm:hidden'}">
            Year
            <select class="input w-full" bind:value={f.year} onchange={() => apply()}>
                <option value={0}>All years</option>
                {#each years as y}<option value={y}>{y}</option>{/each}
            </select>
        </label>
        <label class="label {more ? '' : 'max-sm:hidden'}">
            Sort by
            <select class="input w-full" bind:value={f.sort} onchange={() => apply()}>
                <option value="mixed">Mixed</option>
                <option value="featured">Explanations first</option>
                <option value="newest">Newest first</option>
                <option value="oldest">Oldest first</option>
                <option value="az">Plate text (A–Z)</option>
            </select>
        </label>
        <div class="flex flex-wrap items-center gap-x-6 gap-y-2 sm:col-span-2 lg:col-span-5">
            <button type="button" class="text-sm text-link hover:underline sm:hidden" onclick={() => (more = !more)} aria-expanded={more}>
                {more ? "Fewer filters" : "More filters"}
            </button>
            <label class="flex items-center gap-2 text-sm text-ink">
                <input type="checkbox" bind:checked={f.story} onchange={() => apply()} class="size-4 accent-link" />
                Only plates with an explanation or reviewer comment
            </label>
            {#if filters.q || filters.state || filters.status || filters.year || filters.story}
                <button class="text-sm text-link hover:underline" onclick={() => apply({ q: "", state: "", status: "", year: 0, story: false })}>Clear filters</button>
            {/if}
        </div>
    </div>

    <p class="mt-5 mb-3 text-sm text-muted" aria-live="polite">
        {#if plates.total}
            Showing {plates.from.toLocaleString()}–{plates.to.toLocaleString()} of {plates.total.toLocaleString()} records{filters.q ? ` matching “${filters.q}”` : ""}.
        {:else}
            No records match these filters.
        {/if}
    </p>

    {#if plates.data.length}
        <PlateGrid plates={plates.data} />
    {/if}

    <Pagination paginator={plates} />
</div>
