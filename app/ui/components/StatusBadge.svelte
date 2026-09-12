<script>
    import { STATUS } from "../lib/plate.js"

    let { status } = $props()
    let s = $derived(STATUS[status] ?? STATUS.unknown)
</script>

<span class="inline-flex items-center gap-1.5 text-sm font-medium whitespace-nowrap" style="color: {s.ink}">
    <svg viewBox="0 0 12 12" class="size-3.5 shrink-0" aria-hidden="true">
        <rect width="12" height="12" fill="currentColor" />
        {#if s.mark === "x"}
            <path d="M3.5 3.5l5 5M8.5 3.5l-5 5" stroke="#fff" stroke-width="1.6" />
        {:else if s.mark === "gavel"}
            <path d="M6.9 3.2L5.4 1.7 1.7 5.4l1.5 1.5z" fill="#fff" />
            <path d="M5.2 5.2l4.2 4.2" stroke="#fff" stroke-width="1.4" />
            <path d="M6.3 10.6h4.2" stroke="#fff" stroke-width="1" />
        {:else if s.mark === "check"}
            <path d="M2.8 6.3l2.2 2.2 4.2-4.6" fill="none" stroke="#fff" stroke-width="1.6" />
        {/if}
    </svg>{s.label}
</span>
