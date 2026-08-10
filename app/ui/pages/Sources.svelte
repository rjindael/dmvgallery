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

<div class="page">
    <h1 class="title">Sources</h1>
    <p class="lede">
        {sources.length} public records releases containing {total.toLocaleString()} records. Most were obtained by journalists and by
        requesters on <a href="https://www.muckrock.com" class="link">MuckRock</a>. Each release is downloaded and verified weekly, and
        the original files are linked below.
    </p>

    <nav class="mt-5 flex flex-wrap gap-x-4 gap-y-1 text-sm" aria-label="States">
        {#each grouped as [state, list]}<a href="#state-{list[0].state_code}" class="link">{state}</a>{/each}
    </nav>

    <div class="mt-6 space-y-8">
        {#each grouped as [state, list]}
            <section id="state-{list[0].state_code}" class="scroll-mt-4">
                <h2 class="h2 border-b border-line pb-1">
                    <Link href="/states/{list[0].state?.slug}" class="text-heading no-underline hover:text-link">{state}</Link>
                </h2>
                <div class="space-y-3">
                    {#each list as s}
                        <article id={s.slug} class="box scroll-mt-4 p-4 target:border-link target:bg-[#f5f9fd]">
                            <div class="flex flex-wrap items-baseline justify-between gap-2">
                                <h3 class="font-medium text-heading">{s.title}</h3>
                                <span class="text-sm">{s.rows_count.toLocaleString()} records</span>
                            </div>
                            {#if s.description}<p class="mt-1 text-sm">{s.description}</p>{/if}
                            <p class="mt-1 text-sm text-muted">
                                {s.provenance}{s.years ? ` · ${s.years}` : ""} · {s.format.toUpperCase()}{s.fetched_at ? ` · Last verified ${new Date(s.fetched_at).toLocaleDateString(undefined, { dateStyle: "medium" })}` : ""}
                            </p>
                            <ul class="mt-2 flex flex-wrap gap-x-5 text-sm">
                                {#if s.url}<li><a href={s.url} class="link" rel="noopener">Original file</a></li>{/if}
                                {#if s.page_url}<li><a href={s.page_url} class="link" rel="noopener">Records request</a></li>{/if}
                                <li><Link href="/plates?state={s.state_code}" class="link">Search these records</Link></li>
                            </ul>
                        </article>
                    {/each}
                </div>
            </section>
        {/each}
    </div>
</div>
