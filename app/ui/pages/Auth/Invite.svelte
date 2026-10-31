<script>
    let { link, joined } = $props()
    let copied = $state(false)

    function copy() {
        navigator.clipboard?.writeText(link)
        copied = true
        setTimeout(() => (copied = false), 1500)
    }
</script>

<div class="page max-w-2xl">
    <h1 class="title">Invite</h1>
    <p class="lede">Accounts are by invitation. Anyone with this link can create one.</p>
    <div class="mt-5 flex">
        <input readonly value={link} class="input min-w-0 flex-1 font-mono text-sm" onfocus={e => e.currentTarget.select()} aria-label="Your invite link" />
        <button onclick={copy} class="btn btn-primary -ml-px">{copied ? "Copied" : "Copy link"}</button>
    </div>
    <p class="mt-3 text-sm text-muted">{joined} {joined === 1 ? "person has" : "people have"} joined with your link.</p>
</div>
