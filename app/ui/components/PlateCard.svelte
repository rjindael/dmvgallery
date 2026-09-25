<script>
    import { Link, page } from "circus"
    import Plate from "./Plate.svelte"
    import StatusBadge from "./StatusBadge.svelte"
    import { plateText, stateInfo } from "../lib/plate.js"

    let { plate, story = true } = $props()
    let state = $derived(stateInfo(page.props.stateMap, plate.state_code))
</script>

<Link href="/plates/{plate.id}" class="group block border border-line bg-surface p-3 text-ink no-underline transition hover:border-link">
    <Plate text={plate.text} code={plate.state_code} year={plate.year} />
    <div class="mt-2.5 flex items-center justify-between gap-2">
        <span class="font-mono text-[15px] font-medium tracking-wide text-heading group-hover:text-link">{plateText(plate.text, plate.state_code)}</span>
        <StatusBadge status={plate.status} />
    </div>
    <div class="text-sm text-muted">{state.name}{plate.year ? `, ${plate.year}` : ""}</div>
    {#if story && (plate.customer_meaning || plate.reviewer_comments || plate.reason)}
        <div class="mt-2 space-y-1 border-t border-soft pt-2 text-sm">
            {#if plate.customer_meaning}<p class="line-clamp-2"><span class="text-muted">Applicant:</span> {plate.customer_meaning}</p>{/if}
            {#if plate.reviewer_comments}<p class="line-clamp-2"><span class="text-muted">Reviewer:</span> {plate.reviewer_comments}</p>{/if}
            {#if !plate.customer_meaning && !plate.reviewer_comments}<p class="line-clamp-2"><span class="text-muted">Reason:</span> {plate.reason}</p>{/if}
        </div>
    {/if}
</Link>
