<script>
    import { link, visit } from "./router.js"

    let {
        href,
        method = "get",
        data = undefined,
        replace = false,
        preserveScroll = false,
        preserveState = false,
        prefetch = true,
        only = [],
        children,
        ...rest
    } = $props()

    let options = $derived({ method, data, replace, preserveScroll, preserveState, prefetch: method === "get" && prefetch, only })
</script>

{#if method === "get"}
    <a {href} use:link={options} {...rest}>{@render children?.()}</a>
{:else}
    <button type="button" onclick={() => visit(href, options)} {...rest}>
        {@render children?.()}
    </button>
{/if}
