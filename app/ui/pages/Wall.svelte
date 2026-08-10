<script>
    import Wall3D from "../components/three/Wall3D.svelte"

    let { plates } = $props()
</script>

<div class="page pb-0">
    <h1 class="title">3D Gallery</h1>
    <p class="lede">A walk-through corridor of records. Select a plate to open its record.</p>
</div>
<div class="mx-auto h-[calc(100vh-16rem)] min-h-[26rem] w-full max-w-6xl px-4 sm:px-6">
    <div class="h-full border border-line"><Wall3D {plates} /></div>
</div>
