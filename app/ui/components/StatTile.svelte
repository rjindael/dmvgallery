<script>
    let { label, value, sub = null } = $props()
</script>

<div class="rounded-xl border border-white/5 bg-white/[.03] p-4">
    <div class="text-xs tracking-wide text-zinc-500 uppercase">{label}</div>
    <div class="mt-1 font-plate text-3xl font-semibold tabular-nums text-zinc-100">{typeof value === "number" ? value.toLocaleString() : value}</div>
    {#if sub}<div class="mt-0.5 text-xs text-zinc-500">{sub}</div>{/if}
</div>
