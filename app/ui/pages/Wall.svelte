<script>
    import { Link } from "circus"
    import PlateGrid from "../components/PlateGrid.svelte"
    import Pagination from "../components/Pagination.svelte"

    let { view = "grid", grid = null, plates = [] } = $props()

    // three.js only gets downloaded if someone actually opens the 3d view
    let Wall3D = $derived(view === "3d" ? import("../components/three/Wall3D.svelte") : null)

    const tab = on => `border px-3 py-1.5 text-sm no-underline ${on ? "border-link bg-link text-on-link" : "border-line text-link hover:border-link"}`
</script>

<div class="page {view === '3d' ? 'pb-0' : ''}">
    <div class="flex flex-wrap items-end justify-between gap-3">
        <div>
            <h1 class="title">Gallery</h1>
            <p class="lede">
                {view === "3d" ? "Walk down a hallway of plates. Click one to open its record." : "Every plate on file, shuffled. Click one to open its record."}
            </p>
        </div>
        <div class="flex" role="group" aria-label="View">
            <Link href="/wall" class={tab(view === "grid")} aria-current={view === "grid" ? "page" : null}>Grid</Link>
            <Link href="/wall?view=3d" class="{tab(view === '3d')} -ml-px" aria-current={view === "3d" ? "page" : null}>3D</Link>
        </div>
    </div>

    {#if view === "grid" && grid}
        <p class="mt-4 mb-3 text-sm text-muted">Showing {grid.from.toLocaleString()}–{grid.to.toLocaleString()} of {grid.total.toLocaleString()} plates.</p>
        <PlateGrid plates={grid.data} story={false} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5" />
        <Pagination paginator={grid} />
    {/if}
</div>

{#if view === "3d"}
    <div class="mx-auto mt-4 h-[calc(100vh-16rem)] min-h-[26rem] w-full max-w-6xl px-4 sm:px-6">
        <div class="h-full border border-line">
            {#await Wall3D then mod}
                {@const Corridor = mod.default}
                <Corridor {plates} />
            {/await}
        </div>
    </div>
{/if}
