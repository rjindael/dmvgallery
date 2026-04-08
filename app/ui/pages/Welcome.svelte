<script>
    let { version } = $props()
</script>

<section class="py-16 text-center">
    <h1 class="text-5xl font-black tracking-tight">Step right up 🎪</h1>
    <p class="mt-4 text-lg text-stone-500">
        Circus v{version} is running. Edit <code class="rounded bg-stone-200 px-1">app/ui/pages/Welcome.svelte</code> to get started.
    </p>
    <div class="mt-10 grid gap-4 text-left sm:grid-cols-3">
        <div class="rounded-lg border border-stone-200 bg-white p-5">
            <h2 class="font-semibold">Routes</h2>
            <p class="mt-1 text-sm text-stone-500">app/routes.py</p>
        </div>
        <div class="rounded-lg border border-stone-200 bg-white p-5">
            <h2 class="font-semibold">Models</h2>
            <p class="mt-1 text-sm text-stone-500">app/models, app/db/migrations</p>
        </div>
        <div class="rounded-lg border border-stone-200 bg-white p-5">
            <h2 class="font-semibold">Views</h2>
            <p class="mt-1 text-sm text-stone-500">app/ui/pages</p>
        </div>
    </div>
</section>
