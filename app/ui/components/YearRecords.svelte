<script>
    // the records behind one bar of the by-year chart, with status tabs and paging
    import { router } from "circus"
    import PlateGrid from "./PlateGrid.svelte"
    import Pagination from "./Pagination.svelte"
    import { STATUS } from "../lib/plate.js"

    let { data, path } = $props()

    const tabs = [["", "All"], ["denied", "Denied"], ["banned", "Banned"], ["approved", "Approved"], ["recalled", "Recalled"]]

    function go(params) {
        router.get(path, params, { only: ["year_records"], preserveState: true, preserveScroll: true, replace: true })
    }
</script>

<section class="panel" id="year-records">
    <div class="panel-head">
        <span>Records from {data.year}</span>
        <button type="button" class="font-normal underline" onclick={() => go({})}>Close</button>
    </div>
    <div class="panel-body">
        <div class="flex flex-wrap" role="group" aria-label="Status">
            {#each tabs as [value, label], i}
                <button type="button" onclick={() => go({ year: data.year, ystatus: value })} aria-pressed={data.status === value}
                    class="h-8 border px-3 text-sm {i ? '-ml-px' : ''} {data.status === value ? 'border-link bg-link text-on-link' : 'border-line text-link hover:border-link'}">{label}</button>
            {/each}
        </div>
        <p class="mt-3 mb-3 text-sm text-muted">
            {#if data.total}
                {data.total.toLocaleString()} {data.status ? STATUS[data.status].label.toLowerCase() : ""} {data.total === 1 ? "record" : "records"} from {data.year}{data.total > data.per_page ? `, showing ${data.from}–${data.to}` : ""}.
            {:else}
                No {data.status ? STATUS[data.status].label.toLowerCase() : ""} records from {data.year}.
            {/if}
        </p>
        <PlateGrid plates={data.data} story={false} cols="grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" />
        <Pagination paginator={data} param="ypage" only={["year_records"]} />
    </div>
</section>
