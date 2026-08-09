<script>
    import { Link } from "circus"
    import Hero3D from "../components/three/Hero3D.svelte"
    import Plate from "../components/Plate.svelte"
    import PlateGrid from "../components/PlateGrid.svelte"
    import TileMap from "../components/TileMap.svelte"
    import StatTile from "../components/StatTile.svelte"

    let { overview, states, featured, fresh = [], stories = [], patterns = [] } = $props()
</script>

<section class="relative isolate overflow-hidden border-b border-white/5">
    <div class="absolute inset-0 -z-10 opacity-70"><Hero3D plates={fresh} /></div>
    <div class="pointer-events-none absolute inset-0 -z-10 bg-gradient-to-b from-asphalt/40 via-asphalt/70 to-asphalt"></div>
    <div class="pointer-events-none mx-auto max-w-7xl px-4 pt-24 pb-20 sm:px-6 sm:pt-32">
        <p class="font-plate text-sm tracking-[.3em] text-amber-400 uppercase">Now serving: every state</p>
        <h1 class="mt-3 max-w-3xl font-plate text-5xl leading-[1.05] font-semibold text-white uppercase sm:text-7xl">
            The plates the DMV said no to.
        </h1>
        <p class="mt-6 max-w-xl text-lg text-zinc-300">
            {overview.plates.toLocaleString()} personalized plates from {overview.states} states, pulled out of public records
            requests. What people asked for, what they swore it meant, and what the reviewer thought.
        </p>
        <div class="pointer-events-auto mt-8 flex flex-wrap gap-3">
            <Link href="/play" class="rounded-lg bg-amber-400 px-5 py-2.5 font-semibold text-zinc-900 hover:bg-amber-300">You be the DMV →</Link>
            <Link href="/plates" class="rounded-lg border border-white/15 px-5 py-2.5 font-medium text-white hover:bg-white/10">Browse plates</Link>
            <Link href="/check" class="rounded-lg border border-white/15 px-5 py-2.5 font-medium text-white hover:bg-white/10">Would mine get rejected?</Link>
        </div>
    </div>
</section>

<div class="mx-auto max-w-7xl space-y-20 px-4 py-14 sm:px-6">
    <section class="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatTile label="Plates on file" value={overview.plates} />
        <StatTile label="Denied applications" value={overview.denied} />
        <StatTile label="On do-not-issue lists" value={overview.banned} />
        <StatTile label="With the full story" value={overview.stories} sub="applicant meaning or reviewer notes" />
    </section>

    {#if featured}
        <section class="grid items-center gap-8 rounded-2xl border border-white/5 bg-gradient-to-br from-white/[.05] to-transparent p-6 md:grid-cols-2 md:p-10">
            <div class="mx-auto w-full max-w-md -rotate-2 drop-shadow-2xl">
                <Plate text={featured.text} code={featured.state_code} year={featured.year} stamp={featured.status} />
            </div>
            <div>
                <p class="text-xs tracking-widest text-zinc-500 uppercase">From the review committee</p>
                {#if featured.customer_meaning}
                    <blockquote class="mt-3 text-xl text-zinc-100">
                        <span class="text-zinc-500">The applicant:</span> “{featured.customer_meaning}”
                    </blockquote>
                {/if}
                {#if featured.reviewer_comments}
                    <blockquote class="mt-3 text-xl text-zinc-100">
                        <span class="text-zinc-500">The DMV:</span> “{featured.reviewer_comments}”
                    </blockquote>
                {/if}
                <Link href="/plates/{featured.id}" class="mt-6 inline-block text-amber-400 hover:underline">See the whole file →</Link>
            </div>
        </section>
    {/if}

    <section>
        <div class="mb-6 flex items-end justify-between gap-4">
            <div>
                <h2 class="font-plate text-3xl font-semibold text-white uppercase">Across the country</h2>
                <p class="mt-1 text-zinc-400">States with records we've gotten our hands on. Grey ones haven't released anything usable yet.</p>
            </div>
            <Link href="/states" class="shrink-0 text-sm text-amber-400 hover:underline">All states →</Link>
        </div>
        <TileMap {states} />
    </section>

    {#if stories.length}
        <section>
            <div class="mb-6 flex items-end justify-between gap-4">
                <h2 class="font-plate text-3xl font-semibold text-white uppercase">In their own words</h2>
                <Link href="/plates?story=1" class="shrink-0 text-sm text-amber-400 hover:underline">More stories →</Link>
            </div>
            <PlateGrid plates={stories} cols="sm:grid-cols-2 lg:grid-cols-3" />
        </section>
    {/if}

    {#if patterns.length}
        <section>
            <h2 class="font-plate text-3xl font-semibold text-white uppercase">Repeat offenders</h2>
            <p class="mt-1 text-zinc-400">Strings that keep turning up in rejected plates.</p>
            <div class="mt-6 flex flex-wrap gap-2">
                {#each patterns as p}
                    <Link href="/plates?q={encodeURIComponent(p.pat)}" class="rounded-lg border border-white/10 bg-white/[.03] px-3 py-2 hover:border-amber-400/50">
                        <span class="font-plate text-lg tracking-wider text-white">{p.pat}</span>
                        <span class="ml-2 text-xs text-zinc-500">{p.plates.toLocaleString()} plates · {p.states} states</span>
                    </Link>
                {/each}
            </div>
        </section>
    {/if}

    {#if fresh.length}
        <section>
            <div class="mb-6 flex items-end justify-between gap-4">
                <h2 class="font-plate text-3xl font-semibold text-white uppercase">Pulled at random</h2>
                <Link href="/wall" class="shrink-0 text-sm text-amber-400 hover:underline">Walk the wall in 3D →</Link>
            </div>
            <PlateGrid plates={fresh.slice(0, 12)} story={false} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6" />
        </section>
    {/if}
</div>
