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
            <path d="M5.2 2.9l3.9 3.9-1.6 1.6-3.9-3.9z" fill="#fff" />
            <path d="M5.6 6.1L1.9 9.8" stroke="#fff" stroke-width="1.3" />
            <path d="M6.4 10.7h4.4" stroke="#fff" stroke-width="1.1" />
        {:else if s.mark === "check"}
            <path d="M2.8 6.3l2.2 2.2 4.2-4.6" fill="none" stroke="#fff" stroke-width="1.6" />
        {/if}
    </svg>{s.label}
</span>
