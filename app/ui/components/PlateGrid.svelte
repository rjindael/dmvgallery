<script>
    import PlateCard from "./PlateCard.svelte"

    let { plates = [], story = true, cols = "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4" } = $props()
</script>

<div class="grid gap-4 {cols}">
    {#each plates as plate (plate.id)}
        <PlateCard {plate} {story} />
    {/each}
</div>
