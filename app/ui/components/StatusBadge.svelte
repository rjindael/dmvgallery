<script>
    import { STATUS } from "../lib/plate.js"

    let { status } = $props()
    let s = $derived(STATUS[status] ?? STATUS.unknown)
</script>

<span class="inline-flex items-center gap-1.5 text-sm font-medium whitespace-nowrap" style="color: {s.ink}">
    <span class="size-2.5 rounded-[1px]" style="background: {s.ink}" aria-hidden="true"></span>{s.label}
</span>
