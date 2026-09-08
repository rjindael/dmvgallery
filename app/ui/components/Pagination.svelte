<script>
    import { Link, Pagination } from "circus"

    // circus does the urls and page windows, this just dresses the links
    let { paginator, param = "page", only = [], preserveScroll = false } = $props()

    const cell = "min-w-9 border px-2.5 py-1.5 text-center no-underline"
</script>

<Pagination {paginator} {param} {only} {preserveScroll} class="mt-6 flex flex-wrap items-center justify-center gap-1 text-sm">
    {#snippet item(p)}
        {#if p.kind === "gap"}
            <span class="px-1 text-muted" aria-hidden="true">…</span>
        {:else}
            <Link href={p.href} {only} preserveState={only.length > 0} preserveScroll={preserveScroll || only.length > 0}
                class="{cell} {p.current ? 'border-link bg-link text-on-link' : 'border-line text-link hover:border-link'}"
                aria-current={p.current ? "page" : null}>{p.label}</Link>
        {/if}
    {/snippet}
</Pagination>
