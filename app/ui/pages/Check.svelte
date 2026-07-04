<script>
    import { untrack } from "svelte"
    import { Link, page, router } from "circus"
    import Plate3D from "../components/three/Plate3D.svelte"
    import PlateGrid from "../components/PlateGrid.svelte"

    let { q, state: startState, result } = $props()

    // the inputs start from the url, then belong to the user
    let text = $state(untrack(() => q || ""))
    let code = $state(untrack(() => startState))
    let viewer = $state()
    let states = $derived(Object.values(page.props.stateMap))

    let preview = $derived((text || "YOURPL8").toUpperCase().slice(0, 8))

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
        denied: { title: "Rejected before", body: "Somebody already tried this one and a state said no.", tone: "border-red-500/40 bg-red-500/10 text-red-200" },
        risky: { title: "Risky", body: "Nobody's been turned down for exactly this, but it's close to plates that were.", tone: "border-amber-400/40 bg-amber-400/10 text-amber-200" },
        clear: { title: "No record of trouble", body: "Nothing on file looks like it. No promises — the reviewers are creative.", tone: "border-emerald-500/40 bg-emerald-500/10 text-emerald-200" },
    }
</script>

<div class="mx-auto max-w-6xl px-4 py-10 sm:px-6">
    <h1 class="font-plate text-4xl font-semibold text-white uppercase">Would my plate get rejected?</h1>
    <p class="mt-1 max-w-2xl text-zinc-400">
        Type what you want on your plate. We'll check it against every denied application and do-not-issue list on file, including the
        lookalikes (0 for O, 1 for I, and so on) reviewers are trained to catch.
    </p>

    <form onsubmit={submit} class="mt-8 flex flex-wrap gap-2">
        <input bind:value={text} maxlength="8" placeholder="L8R G8R" aria-label="Plate text" autocomplete="off"
            class="w-full rounded-lg border border-white/10 bg-zinc-900 px-4 py-3 font-plate text-2xl tracking-[.2em] text-white uppercase placeholder:text-zinc-600 focus:border-amber-400/60 focus:outline-none sm:w-80" />
        <select bind:value={code} class="rounded-lg border border-white/10 bg-zinc-900 px-3 py-3" aria-label="State style">
            {#each states as s}<option value={s.code}>{s.name}</option>{/each}
        </select>
        <button class="rounded-lg bg-amber-400 px-6 py-3 font-semibold text-zinc-900 hover:bg-amber-300">Check</button>
    </form>

    <div class="mt-6 rounded-2xl border border-white/5 bg-gradient-to-b from-white/[.04] to-transparent">
        <Plate3D bind:this={viewer} text={preview} {code} stamp={result && text.toUpperCase() === result.text ? (result.verdict === "denied" ? "denied" : null) : null} height="h-64 sm:h-80" />
        <div class="flex justify-end px-4 pb-3">
            <button onclick={download} class="text-sm text-zinc-400 hover:text-white">Download image</button>
        </div>
    </div>

    {#if result}
        {@const v = VERDICTS[result.verdict]}
        <div class="mt-8 rounded-xl border p-5 {v.tone}">
            <div class="font-plate text-2xl font-semibold uppercase">{v.title}</div>
            <p class="mt-1">{v.body}</p>
            {#if result.rejected_in.length}
                <p class="mt-2 text-sm">Turned down or listed in: <b>{result.rejected_in.map(c => page.props.stateMap[c]?.name ?? c).join(", ")}</b></p>
            {/if}
            {#if result.approved_in.length}
                <p class="mt-1 text-sm">Approved after review in: <b>{result.approved_in.map(c => page.props.stateMap[c]?.name ?? c).join(", ")}</b></p>
            {/if}
            {#if !result.valid}
                <p class="mt-2 text-sm opacity-80">Heads up: most states won't let you use some of those characters anyway.</p>
            {/if}
        </div>

        {#if result.exact.length}
            <section class="mt-10">
                <h2 class="mb-4 font-plate text-2xl font-semibold text-white uppercase">Exact matches</h2>
                <PlateGrid plates={result.exact} />
            </section>
        {/if}
        {#if result.lookalike.length}
            <section class="mt-10">
                <h2 class="mb-4 font-plate text-2xl font-semibold text-white uppercase">Lookalikes</h2>
                <PlateGrid plates={result.lookalike} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
            </section>
        {/if}
        {#if result.contains.length}
            <section class="mt-10">
                <h2 class="mb-2 font-plate text-2xl font-semibold text-white uppercase">Hiding inside</h2>
                <p class="mb-4 text-zinc-400">Your plate contains these, and each one has been rejected on its own somewhere.</p>
                <div class="flex flex-wrap gap-2">
                    {#each result.contains as c}
                        <Link href="/plates/{c.id}" class="rounded-md border border-white/10 px-3 py-1.5 font-plate tracking-wider hover:border-amber-400/50">
                            {c.text} <span class="text-xs text-zinc-500">{c.state_code}</span>
                        </Link>
                    {/each}
                </div>
            </section>
        {/if}
        {#if result.similar.length}
            <section class="mt-10">
                <h2 class="mb-4 font-plate text-2xl font-semibold text-white uppercase">Similar plates</h2>
                <PlateGrid plates={result.similar} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
            </section>
        {/if}
    {/if}
</div>
