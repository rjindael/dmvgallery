<script>
    import { Link } from "circus"
    import PlateGrid from "../components/PlateGrid.svelte"

    let { plates } = $props()
</script>

<div class="mx-auto max-w-7xl px-4 py-10 sm:px-6">
    <h1 class="font-plate text-4xl font-semibold text-white uppercase">Your favorites</h1>
    {#if plates.length}
        <div class="mt-8"><PlateGrid {plates} /></div>
    {:else}
        <p class="mt-4 text-zinc-400">Nothing saved yet. Hit ☆ Save on any plate. <Link href="/plates?story=1" class="text-amber-400 hover:underline">Start browsing →</Link></p>
    {/if}
</div>
