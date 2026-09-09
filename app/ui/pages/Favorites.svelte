<script>
    import { Link } from "circus"
    import PlateGrid from "../components/PlateGrid.svelte"
    import Pagination from "../components/Pagination.svelte"

    let { plates } = $props()
</script>

<div class="page">
    <h1 class="title">Saved Plates</h1>
    {#if plates.total}
        <p class="mt-2 text-sm text-muted">{plates.total.toLocaleString()} saved {plates.total === 1 ? "plate" : "plates"}.</p>
        <div class="mt-4"><PlateGrid plates={plates.data} /></div>
        <Pagination paginator={plates} />
    {:else}
        <p class="mt-3">You haven't saved any plates yet. Use the Save button on any plate's page. <Link href="/plates" class="link">Search plates</Link>.</p>
    {/if}
</div>
