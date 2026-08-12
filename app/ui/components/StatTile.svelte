<script>
    let { label, value, sub = null } = $props()
</script>

<div class="border-l-4 border-band bg-wash px-4 py-3">
    <div class="text-[26px] leading-tight font-medium text-heading">{typeof value === "number" ? value.toLocaleString() : value}</div>
    <div class="text-sm text-muted">{label}</div>
    {#if sub}<div class="text-xs text-muted">{sub}</div>{/if}
</div>
