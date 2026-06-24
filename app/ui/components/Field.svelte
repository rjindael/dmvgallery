<script>
    let { label, name, type = "text", value = $bindable(""), error = null, ...rest } = $props()
</script>

<label class="block">
    <span class="text-sm font-medium">{label}</span>
    <input
        {name}
        {type}
        bind:value
        class="mt-1 block w-full rounded-md border bg-zinc-900 px-3 py-2 text-zinc-100 outline-none focus:ring-2 focus:ring-amber-400/40 {error ? 'border-red-400' : 'border-white/10'}"
        {...rest}
    />
    {#if error}
        <span class="mt-1 block text-sm text-red-600">{error}</span>
    {/if}
</label>
