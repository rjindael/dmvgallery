<script>
    import { Link, page } from "circus"
    import TileMap from "../../components/TileMap.svelte"

    let { states } = $props()
    // /states?arrange opens the tile layout editor
    let arrange = $derived(new URL(page.url, "http://x").searchParams.has("arrange"))
    let withData = $derived(states.filter(s => s.plates > 0).sort((a, b) => a.name.localeCompare(b.name)))
    let all = $derived([...states].sort((a, b) => a.name.localeCompare(b.name)))
    const n = v => (v ? v.toLocaleString() : "—")
</script>

<div class="page">
    <h1 class="title">Map</h1>
    <p class="lede">
        {withData.length} of the 50 states and DC have released records.
    </p>

    <section class="panel mt-6 max-w-4xl">
        <div class="panel-head">Records by State</div>
        <div class="panel-body"><TileMap {states} {arrange} /></div>
    </section>

    <section class="mt-8">
        <h2 class="h2">State by State</h2>
        <div class="overflow-x-auto">
            <table class="table">
                <thead>
                    <tr>
                        <th>State</th>
                        <th>Years</th>
                        <th class="text-right">Records</th>
                        <th class="text-right">Denied</th>
                        <th class="text-right">Banned</th>
                        <th class="hidden text-right sm:table-cell">Approved</th>
                        <th class="hidden text-right sm:table-cell">Recalled</th>
                    </tr>
                </thead>
                <tbody>
                    {#each all as s (s.code)}
                        <tr class={s.plates ? "" : "text-muted"}>
                            <td><Link href="/states/{s.slug}" class="link">{s.name}</Link></td>
                            <td>{s.first_year ? `${s.first_year}${s.last_year !== s.first_year ? `–${s.last_year}` : ""}` : s.plates ? "—" : "N/A"}</td>
                            <td class="text-right font-medium">{s.plates ? n(s.plates) : "N/A"}</td>
                            <td class="text-right">{n(s.denied)}</td>
                            <td class="text-right">{n(s.banned)}</td>
                            <td class="hidden text-right sm:table-cell">{n(s.approved)}</td>
                            <td class="hidden text-right sm:table-cell">{n(s.recalled)}</td>
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>
    </section>
</div>
