<script>
    let { link, joined } = $props()
    let copied = $state(false)

    function copy() {
        navigator.clipboard?.writeText(link)
        copied = true
        setTimeout(() => (copied = false), 1500)
    }
</script>

<div class="mx-auto max-w-lg space-y-3 rounded-lg border border-stone-200 bg-white p-6">
    <h1 class="text-xl font-semibold">Invite someone</h1>
    <p class="text-stone-600">Sign ups are invite only. Anyone with this link can make an account.</p>
    <div class="flex gap-2">
        <input readonly value={link} class="min-w-0 flex-1 rounded border border-stone-300 px-3 py-2 font-mono text-sm" onfocus={e => e.currentTarget.select()} />
        <button onclick={copy} class="rounded bg-rose-600 px-4 text-white hover:bg-rose-700">{copied ? "Copied" : "Copy"}</button>
    </div>
    <p class="text-sm text-stone-500">{joined} {joined === 1 ? "person has" : "people have"} joined with your link.</p>
</div>
