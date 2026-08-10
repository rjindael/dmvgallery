<script>
    let { label, name, type = "text", value = $bindable(""), error = null, ...rest } = $props()
</script>

<label class="label">
    <span>{label}</span>
    <input {name} {type} bind:value class="input w-full {error ? 'border-denied' : ''}" {...rest} />
    {#if error}
        <span class="text-sm text-denied">{error}</span>
    {/if}
</label>
