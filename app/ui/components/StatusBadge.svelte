<script>
    import { STATUS } from "../lib/plate.js"

    let { status } = $props()
    let s = $derived(STATUS[status] ?? STATUS.unknown)
</script>

<span class="inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-semibold tracking-wide uppercase"
    style="border-color: {s.ink}; color: {s.ink}">
    <span class="size-1.5 rounded-full" style="background: {s.ink}"></span>
    {s.label}
</span>
