<script>
    import { Link } from "circus"
    import PlateGrid from "../components/PlateGrid.svelte"

    let { plates } = $props()
</script>

<div class="page">
    <h1 class="title">Saved Plates</h1>
    {#if plates.length}
        <div class="mt-6"><PlateGrid {plates} /></div>
    {:else}
        <p class="mt-3">You haven't saved any plates yet. Use the Save button on any plate's page. <Link href="/plates" class="link">Search plates</Link>.</p>
    {/if}
</div>
