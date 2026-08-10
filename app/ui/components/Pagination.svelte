<script>
    import { Link } from "circus"

    let { page, last, href } = $props()

    let pages = $derived.by(() => {
        const out = new Set([1, last, page - 2, page - 1, page, page + 1, page + 2])
        return [...out].filter(p => p >= 1 && p <= last).sort((a, b) => a - b)
    })

    const cell = "min-w-9 rounded-[2px] border px-2.5 py-1.5 text-center no-underline"
</script>

{#if last > 1}
    <nav class="mt-8 flex flex-wrap items-center justify-center gap-1 text-sm" aria-label="Pagination">
        {#if page > 1}
            <Link href={href(page - 1)} preserveScroll={false} class="{cell} border-line text-link hover:border-link">Previous</Link>
        {/if}
        {#each pages as p, i}
            {#if i > 0 && p - pages[i - 1] > 1}<span class="px-1 text-muted">…</span>{/if}
            <Link href={href(p)} class="{cell} {p === page ? 'border-link bg-link text-white' : 'border-line text-link hover:border-link'}" aria-current={p === page ? "page" : null}>
                {p.toLocaleString()}
            </Link>
        {/each}
        {#if page < last}
            <Link href={href(page + 1)} class="{cell} border-line text-link hover:border-link">Next</Link>
        {/if}
    </nav>
{/if}
