<script>
    import Link from "./Link.svelte"
    import { page as current } from "./state.svelte.js"

    /*
     * <Pagination paginator={plates} />
     *
     * paginator is whatever Paginator.to_dict() sent down. Links keep the rest of the
     * query string and only swap the page number. Pass `only` to reload just the props
     * that changed, `param` when a page has more than one list, and an `item` snippet
     * to draw the links yourself:
     *
     *     {#snippet item(p)}<Link href={p.href} class:on={p.current}>{p.label}</Link>{/snippet}
     */
    let {
        paginator,
        param = "page",
        href = null,
        only = [],
        preserveScroll = false,
        item = null,
        class: klass = "",
        label = "Pagination",
    } = $props()

    function url(n) {
        if (href) return href(n)
        const u = new URL(current.url, "http://circus.local")
        if (n === 1) u.searchParams.delete(param)
        else u.searchParams.set(param, n)
        return u.pathname + u.search
    }

    // older payloads without `pages`: just the ends and the neighbours
    function fallback(p, last) {
        const keep = [...new Set([1, p - 1, p, p + 1, last])].filter(n => n >= 1 && n <= last).sort((a, b) => a - b)
        return keep.flatMap((n, i) => (i && n - keep[i - 1] > 1 ? [null, n] : [n]))
    }

    let items = $derived.by(() => {
        const p = paginator.page, last = paginator.last_page
        const out = []
        if (p > 1) out.push({ kind: "prev", page: p - 1, href: url(p - 1), label: "Previous", current: false })
        for (const n of paginator.pages ?? fallback(p, last)) {
            if (n === null) out.push({ kind: "gap", page: null, href: null, label: "…", current: false })
            else out.push({ kind: "page", page: n, href: url(n), label: n.toLocaleString(), current: n === p })
        }
        if (p < last) out.push({ kind: "next", page: p + 1, href: url(p + 1), label: "Next", current: false })
        return out
    })
</script>

{#if paginator && paginator.last_page > 1}
    <nav class="circus-pagination {klass}" aria-label={label}>
        {#each items as p, i (i)}
            {#if item}
                {@render item(p)}
            {:else if p.kind === "gap"}
                <span aria-hidden="true">…</span>
            {:else}
                <Link href={p.href} {only} {preserveScroll} preserveState={only.length > 0} aria-current={p.current ? "page" : null}
                    rel={p.kind === "prev" ? "prev" : p.kind === "next" ? "next" : null}>{p.label}</Link>
            {/if}
        {/each}
    </nav>
{/if}
