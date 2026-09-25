<script>
    import { untrack } from "svelte"
    import { Link, page, router } from "circus"
    import Plate3D from "../components/three/Plate3D.svelte"
    import PlateGrid from "../components/PlateGrid.svelte"
    import { plateText } from "../lib/plate.js"

    let { q, state: startState, result } = $props()

    // the inputs start from the url, then belong to the user
    let text = $state(untrack(() => q || ""))
    let code = $state(untrack(() => startState))
    let viewer = $state()
    let states = $derived(Object.values(page.props.stateMap))

    let preview = $derived((text || "SAMPLE").toUpperCase().slice(0, 8))
    // "Texas, Utah and Vermont"
    const and = new Intl.ListFormat("en", { type: "conjunction" })
    const names = codes => and.format(codes.map(c => page.props.stateMap[c]?.name ?? c))

    function submit(e) {
        e?.preventDefault()
        if (!text.trim()) return
        router.get("/check", { q: text.trim(), state: code }, { preserveState: true, preserveScroll: true })
    }

    function download() {
        const url = viewer?.snapshot()
        if (!url) return
        const a = document.createElement("a")
        a.href = url
        a.download = `${preview}-${code}.png`
        a.click()
    }

    const VERDICTS = {
        denied: {
            title: "Rejected before",
            body: "At least one state has denied this plate or put it on a banned list.",
            tone: "border-denied bg-denied-wash",
        },
        risky: {
            title: "Close to rejected plates",
            body: "There's no exact match, but plates like it have been rejected.",
            tone: "border-recalled bg-recalled-wash",
        },
        clear: {
            title: "No matches",
            body: "Nothing on file matches this plate. That doesn't mean it would be approved.",
            tone: "border-approved bg-approved-wash",
        },
    }
</script>

<div class="page">
    <h1 class="title">Lookup</h1>
    <p class="lede">
        Check a plate against every denied application and banned list on file. It also catches common swaps like 0 for O and 1 for I.
    </p>

    <form onsubmit={submit} class="mt-5 grid gap-3 border border-line bg-wash p-4 sm:grid-cols-[16rem_14rem_auto]">
        <label class="label">
            Plate text (up to 8 characters)
            <input bind:value={text} maxlength="8" placeholder="ABC1234" autocomplete="off" class="input w-full font-mono text-lg tracking-[.15em] uppercase" />
        </label>
        <label class="label">
            Plate design
            <select bind:value={code} class="input w-full">
                {#each states as s}<option value={s.code}>{s.name}</option>{/each}
            </select>
        </label>
        <div class="flex items-end"><button class="btn btn-primary">Check</button></div>
    </form>

    <section class="box mt-5 bg-wash">
        <Plate3D bind:this={viewer} text={preview} {code} height="h-56 sm:h-72" />
        <div class="flex justify-end border-t border-line bg-surface px-4 py-2">
            <button onclick={download} class="text-sm text-link hover:underline">Download image (PNG)</button>
        </div>
    </section>

    {#if result}
        {@const v = VERDICTS[result.verdict]}
        <div class="mt-6 border-l-4 px-4 py-3 {v.tone}" role="status">
            <h2 class="font-medium text-heading">{v.title}</h2>
            <p class="mt-1">{v.body}</p>
            {#if result.rejected_in.length}<p class="mt-2 text-sm">Rejected in {names(result.rejected_in)}.</p>{/if}
            {#if result.approved_in.length}<p class="mt-1 text-sm">Approved after review in {names(result.approved_in)}.</p>{/if}
            {#if !result.valid}<p class="mt-2 text-sm">Most states don't allow some of these characters.</p>{/if}
        </div>

        {#if result.exact.length}
            <section class="mt-8">
                <h2 class="h2">Exact Matches</h2>
                <PlateGrid plates={result.exact} />
            </section>
        {/if}
        {#if result.lookalike.length}
            <section class="mt-8">
                <h2 class="h2">Lookalikes</h2>
                <PlateGrid plates={result.lookalike} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
            </section>
        {/if}
        {#if result.contains.length}
            <section class="mt-8">
                <h2 class="h2">Rejected Combinations Inside This Plate</h2>
                <p class="-mt-1 mb-3 text-sm text-muted">Each of these has been rejected on its own.</p>
                <ul class="flex flex-wrap gap-x-5 gap-y-1">
                    {#each result.contains as c}
                        <li><Link href="/plates/{c.id}" class="link font-mono">{plateText(c.text, c.state_code)}</Link> <span class="text-sm text-muted">({c.state_code})</span></li>
                    {/each}
                </ul>
            </section>
        {/if}
        {#if result.similar.length}
            <section class="mt-8">
                <h2 class="h2">Similar Plates</h2>
                <PlateGrid plates={result.similar} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
            </section>
        {/if}
    {/if}
</div>
