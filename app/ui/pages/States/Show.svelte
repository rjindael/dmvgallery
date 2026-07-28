<script>
    import { Link } from "circus"
    import Plate3D from "../../components/three/Plate3D.svelte"
    import PlateGrid from "../../components/PlateGrid.svelte"
    import StatTile from "../../components/StatTile.svelte"
    import YearColumns from "../../components/charts/YearColumns.svelte"
    import Bars from "../../components/charts/Bars.svelte"

    let { state, sources, missing = null, years = [], reasons = [], stories = [], plates = [] } = $props()
</script>

<div class="mx-auto max-w-7xl px-4 py-10 sm:px-6">
    <nav class="text-sm text-zinc-500"><Link href="/states" class="hover:text-zinc-300">States</Link> / <span class="text-zinc-300">{state.name}</span></nav>

    <div class="mt-4 grid items-center gap-8 lg:grid-cols-2">
        <div>
            <h1 class="font-plate text-5xl font-semibold text-white uppercase">{state.name}</h1>
            {#if state.plates}
                <p class="mt-3 text-lg text-zinc-300">
                    {state.plates.toLocaleString()} plates on file{state.first_year ? `, ${state.first_year}${state.last_year !== state.first_year ? `–${state.last_year}` : ""}` : ""}.
                </p>
                <div class="mt-6 flex gap-3">
                    <Link href="/plates?state={state.code}" class="rounded-lg bg-amber-400 px-4 py-2 font-semibold text-zinc-900 hover:bg-amber-300">Browse {state.code} plates</Link>
                    <Link href="/check?state={state.code}" class="rounded-lg border border-white/15 px-4 py-2 hover:bg-white/10">Check a plate</Link>
                </div>
            {:else}
                <p class="mt-3 text-lg text-zinc-400">Nothing on file for {state.name}.</p>
                {#if missing}<p class="mt-2 text-zinc-400">{missing}</p>{/if}
                <p class="mt-2 text-zinc-400">
                    If you've got a public records response with rejected plates in it,
                    <a href="https://github.com/rjindael/dmvgallery/issues" class="text-amber-400 hover:underline">send it over</a>.
                </p>
            {/if}
        </div>
        <Plate3D text={plates[0]?.text ?? state.code} code={state.code} stamp={plates[0]?.status} height="h-64" />
    </div>

    {#if state.plates}
        <section class="mt-10 grid grid-cols-2 gap-3 md:grid-cols-4">
            <StatTile label="Denied" value={state.denied} />
            <StatTile label="Banned" value={state.banned} />
            <StatTile label="Approved after review" value={state.approved} />
            <StatTile label="Recalled" value={state.recalled} />
        </section>

        <div class="mt-12 grid gap-10 lg:grid-cols-2">
            {#if years.length > 1}
                <section>
                    <h2 class="mb-4 font-plate text-xl font-semibold text-white uppercase">By year</h2>
                    <YearColumns {years} />
                </section>
            {/if}
            {#if reasons.length}
                <section>
                    <h2 class="mb-4 font-plate text-xl font-semibold text-white uppercase">Reasons given</h2>
                    <Bars rows={reasons.map(r => ({ label: r.reason, value: r.plates, href: `/plates?state=${state.code}&q=${encodeURIComponent(r.reason)}` }))} />
                </section>
            {/if}
        </div>

        {#if stories.length}
            <section class="mt-14">
                <h2 class="mb-5 font-plate text-2xl font-semibold text-white uppercase">With the paperwork</h2>
                <PlateGrid plates={stories} cols="sm:grid-cols-2 lg:grid-cols-3" />
            </section>
        {/if}

        <section class="mt-14">
            <h2 class="mb-5 font-plate text-2xl font-semibold text-white uppercase">A handful from the pile</h2>
            <PlateGrid {plates} story={false} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6" />
        </section>
    {/if}

    {#if sources.length}
        <section class="mt-14">
            <h2 class="mb-4 font-plate text-2xl font-semibold text-white uppercase">Records</h2>
            <div class="divide-y divide-white/5 rounded-xl border border-white/5">
                {#each sources as s}
                    <div class="flex flex-wrap items-baseline justify-between gap-2 px-4 py-3">
                        <div>
                            <div class="text-zinc-100">{s.title}</div>
                            <div class="text-sm text-zinc-500">{s.provenance}</div>
                        </div>
                        <div class="text-sm text-zinc-400">{s.rows_count.toLocaleString()} plates</div>
                    </div>
                {/each}
            </div>
        </section>
    {/if}
</div>
