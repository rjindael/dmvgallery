<script>
    import { Link } from "circus"
    import TileMap from "../../components/TileMap.svelte"

    let { states } = $props()
    let withData = $derived(states.filter(s => s.plates > 0).sort((a, b) => a.name.localeCompare(b.name)))
    let without = $derived(states.filter(s => !s.plates))
    const n = v => (v ? v.toLocaleString() : "—")
</script>

<div class="page">
    <h1 class="title">States</h1>
    <p class="lede">
        Records are on file for {withData.length} of 51 jurisdictions (50 states and the District of Columbia).
        {#if without.length}No usable records have been released by {without.map(s => s.name).join(" or ")}.{/if}
    </p>

    <section class="panel mt-6 max-w-4xl">
        <div class="panel-head">Records by State</div>
        <div class="panel-body"><TileMap {states} /></div>
    </section>

    <section class="mt-8">
        <h2 class="h2">Summary by State</h2>
        <div class="overflow-x-auto">
            <table class="table">
                <thead>
                    <tr>
                        <th>State</th>
                        <th>Years</th>
                        <th class="text-right">Records</th>
                        <th class="text-right">Denied</th>
                        <th class="text-right">Do not issue</th>
                        <th class="text-right">Approved</th>
                        <th class="text-right">Recalled</th>
                    </tr>
                </thead>
                <tbody>
                    {#each withData as s (s.code)}
                        <tr>
                            <td><Link href="/states/{s.slug}" class="link">{s.name}</Link></td>
                            <td>{s.first_year ? `${s.first_year}${s.last_year !== s.first_year ? `–${s.last_year}` : ""}` : "—"}</td>
                            <td class="text-right font-medium">{n(s.plates)}</td>
                            <td class="text-right">{n(s.denied)}</td>
                            <td class="text-right">{n(s.banned)}</td>
                            <td class="text-right">{n(s.approved)}</td>
                            <td class="text-right">{n(s.recalled)}</td>
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>
    </section>

    {#if without.length}
        <section class="mt-8">
            <h2 class="h2">No Records Available</h2>
            <ul class="flex flex-wrap gap-x-6 gap-y-1">
                {#each without as s}<li><Link href="/states/{s.slug}" class="link">{s.name}</Link></li>{/each}
            </ul>
        </section>
    {/if}
</div>
