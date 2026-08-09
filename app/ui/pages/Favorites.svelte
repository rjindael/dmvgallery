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
        <p class="mt-3">You have not saved any records. Use "Save this record" on a record page to add it here. <Link href="/plates" class="link">Search records</Link>.</p>
    {/if}
</div>
