<script>
    import { Link, page } from "circus"
    import Plate from "./Plate.svelte"
    import StatusBadge from "./StatusBadge.svelte"
    import { stateInfo } from "../lib/plate.js"

    let { plate, story = true } = $props()
    let state = $derived(stateInfo(page.props.stateMap, plate.state_code))
</script>

<Link href="/plates/{plate.id}"
    class="group block rounded-xl border border-white/5 bg-white/[.03] p-3 transition hover:-translate-y-0.5 hover:border-white/15 hover:bg-white/[.06]">
    <div class="transition duration-300 group-hover:[transform:perspective(600px)_rotateX(8deg)_rotateY(-6deg)]">
        <Plate text={plate.text} code={plate.state_code} year={plate.year} stamp={plate.status} />
    </div>
    <div class="mt-3 flex items-center justify-between gap-2 text-xs text-zinc-400">
        <span class="truncate">{state.name}{plate.year ? ` · ${plate.year}` : ""}</span>
        <StatusBadge status={plate.status} />
    </div>
    {#if story && (plate.customer_meaning || plate.reason)}
        <p class="mt-2 line-clamp-2 text-sm text-zinc-300">
            {#if plate.customer_meaning}“{plate.customer_meaning}”{:else}{plate.reason}{/if}
        </p>
    {/if}
</Link>
