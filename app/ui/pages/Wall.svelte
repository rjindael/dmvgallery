<script>
    import Wall3D from "../components/three/Wall3D.svelte"

    let { plates } = $props()
</script>

<div class="h-[calc(100vh-8rem)] min-h-[28rem] w-full">
    <Wall3D {plates} />
</div>
