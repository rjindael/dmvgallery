<script>
    import { untrack } from "svelte"
    import { page } from "./state.svelte.js"

    let { initial, defaultLayout = null, register } = $props()

    // initial/register are only read once on mount, swaps come through register
    let current = $state.raw(untrack(() => initial))
    let key = $state(0)

    untrack(() => register)((mod, next, keep) => {
        current = mod
        if (!keep) key++
    })

    let Page = $derived(current.default)
    let Layout = $derived(current.layout === false ? null : (current.layout ?? defaultLayout))
</script>

{#if Layout}
    <Layout {...page.props}>
        {#key key}
            <Page {...page.props} />
        {/key}
    </Layout>
{:else}
    {#key key}
        <Page {...page.props} />
    {/key}
{/if}
