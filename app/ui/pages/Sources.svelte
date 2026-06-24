<script>
    import { Link } from "circus"

    let { sources } = $props()

    let grouped = $derived.by(() => {
        const out = new Map()
        for (const s of sources) {
            const key = s.state?.name ?? s.state_code
            if (!out.has(key)) out.set(key, [])
            out.get(key).push(s)
        }
        return [...out.entries()].sort((a, b) => a[0].localeCompare(b[0]))
    })
    let total = $derived(sources.reduce((a, s) => a + s.rows_count, 0))
</script>

<div class="mx-auto max-w-5xl px-4 py-10 sm:px-6">
    <h1 class="font-plate text-4xl font-semibold text-white uppercase">Sources</h1>
    <p class="mt-2 max-w-3xl text-zinc-400">
        {sources.length} public records releases, {total.toLocaleString()} plates. Most came from journalists and
        <a href="https://www.muckrock.com" class="text-amber-400 hover:underline">MuckRock</a> users filing requests with state DMVs.
        Everything gets re-downloaded and re-checked every week, and you can grab the original files below.
    </p>

    <div class="mt-10 space-y-10">
        {#each grouped as [state, list]}
            <section>
                <h2 class="mb-3 font-plate text-2xl font-semibold text-white uppercase">
                    <Link href="/states/{list[0].state?.slug}" class="hover:text-amber-400">{state}</Link>
                </h2>
                <div class="space-y-3">
                    {#each list as s}
                        <article id={s.slug} class="scroll-mt-24 rounded-xl border border-white/5 bg-white/[.03] p-5 target:border-amber-400/50">
                            <div class="flex flex-wrap items-baseline justify-between gap-2">
                                <h3 class="text-lg text-zinc-100">{s.title}</h3>
                                <span class="font-mono text-sm tabular-nums text-zinc-400">{s.rows_count.toLocaleString()} plates</span>
                            </div>
                            {#if s.description}<p class="mt-1 text-zinc-400">{s.description}</p>{/if}
                            <p class="mt-2 text-sm text-zinc-500">{s.provenance}{s.years ? ` · ${s.years}` : ""} · {s.format.toUpperCase()}</p>
                            <div class="mt-3 flex flex-wrap gap-4 text-sm">
                                {#if s.url}<a href={s.url} class="text-amber-400 hover:underline" rel="noopener">Original file</a>{/if}
                                {#if s.page_url}<a href={s.page_url} class="text-amber-400 hover:underline" rel="noopener">About this release</a>{/if}
                                <Link href="/plates?state={s.state_code}" class="text-zinc-400 hover:underline">Browse</Link>
                                {#if s.fetched_at}<span class="text-zinc-600">Checked {new Date(s.fetched_at).toLocaleDateString()}</span>{/if}
                            </div>
                        </article>
                    {/each}
                </div>
            </section>
        {/each}
    </div>
</div>
