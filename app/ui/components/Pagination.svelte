<script>
    import { Link } from "circus"

    let { page, last, href } = $props()

    let pages = $derived.by(() => {
        const out = new Set([1, last, page - 2, page - 1, page, page + 1, page + 2])
        return [...out].filter(p => p >= 1 && p <= last).sort((a, b) => a - b)
    })
</script>

{#if last > 1}
    <nav class="mt-10 flex flex-wrap items-center justify-center gap-1 text-sm" aria-label="Pagination">
        {#if page > 1}
            <Link href={href(page - 1)} preserveScroll={false} class="rounded px-3 py-1.5 hover:bg-white/10">← Prev</Link>
        {/if}
        {#each pages as p, i}
            {#if i > 0 && p - pages[i - 1] > 1}<span class="px-1 text-zinc-500">…</span>{/if}
            <Link href={href(p)} class="rounded px-3 py-1.5 {p === page ? 'bg-amber-400 font-semibold text-zinc-900' : 'hover:bg-white/10'}">
                {p.toLocaleString()}
            </Link>
        {/each}
        {#if page < last}
            <Link href={href(page + 1)} class="rounded px-3 py-1.5 hover:bg-white/10">Next →</Link>
        {/if}
    </nav>
{/if}
