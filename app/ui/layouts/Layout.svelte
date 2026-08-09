<script>
    import { Link, page, router } from "circus"

    let { children } = $props()
    let user = $derived(page.props.auth?.user)
    let flash = $derived(page.props.flash ?? {})
    let menu = $state(false)
    let q = $state("")

    const nav = [
        ["/plates", "Search Records"],
        ["/states", "States"],
        ["/check", "Plate Lookup"],
        ["/play", "Review Exercise"],
        ["/stats", "Statistics"],
        ["/wall", "3D Gallery"],
        ["/sources", "Sources"],
    ]

    function active(href) {
        return page.url === href || page.url.startsWith(href + "/") || page.url.startsWith(href + "?")
    }

    function search(e) {
        e.preventDefault()
        if (!q.trim()) return
        router.get("/plates", { q: q.trim() })
        q = ""
        menu = false
    }

    $effect(() => {
        page.url
        menu = false
    })
</script>

<div class="flex min-h-screen flex-col">
    <header class="bg-black text-white">
        <div class="mx-auto flex max-w-6xl items-center gap-4 px-4 py-2.5 sm:px-6">
            <Link href="/" class="flex shrink-0 items-center gap-3 text-white no-underline">
                <svg viewBox="0 0 40 20" class="h-6 w-12" aria-hidden="true">
                    <rect x="1" y="1" width="38" height="18" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.6" />
                    <text x="20" y="14.2" text-anchor="middle" font-size="10" font-weight="700" fill="currentColor" font-family="Roboto, Arial">DMV</text>
                </svg>
                <span class="text-2xl font-light tracking-[.01em]">DMV Gallery</span>
            </Link>
            <form onsubmit={search} class="ml-auto hidden md:block" role="search">
                <input bind:value={q} type="search" placeholder="Search plate records" aria-label="Search plate records"
                    class="h-9 w-64 rounded-[2px] border border-[#555] bg-black px-3 text-sm text-white placeholder:text-[#999] focus:border-white focus:outline-none" />
            </form>
            <div class="hidden items-center gap-4 text-sm md:flex">
                {#if user}
                    <Link href="/favorites" class="text-white no-underline hover:underline">Saved plates</Link>
                    <button class="rounded-[2px] border border-[#555] px-3 py-1.5 hover:border-white" onclick={() => router.post("/logout")}>Sign out</button>
                {:else}
                    <Link href="/login" class="rounded-[2px] border border-[#555] px-3 py-1.5 text-white no-underline hover:border-white">Sign in</Link>
                {/if}
            </div>
            <button class="ml-auto rounded-[2px] border border-[#555] p-1.5 md:ml-0 lg:hidden" onclick={() => (menu = !menu)}
                aria-label="Menu" aria-expanded={menu}>
                <svg viewBox="0 0 24 24" class="size-5" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
            </button>
        </div>
    </header>

    <nav class="hidden border-b border-line bg-wash lg:block" aria-label="Main">
        <div class="mx-auto flex max-w-6xl px-4 sm:px-6">
            {#each nav as [href, label]}
                <Link {href} class="border-b-[3px] px-3 py-2.5 text-[15px] no-underline {active(href) ? 'border-link font-medium text-heading' : 'border-transparent text-ink hover:text-link'}">{label}</Link>
            {/each}
        </div>
    </nav>

    {#if menu}
        <nav class="border-b border-line bg-wash px-4 pb-3 lg:hidden" aria-label="Main">
            <form onsubmit={search} class="pt-3 md:hidden" role="search">
                <input bind:value={q} type="search" placeholder="Search plate records" aria-label="Search plate records" class="input w-full" />
            </form>
            <div class="mt-2 grid">
                {#each nav as [href, label]}
                    <Link {href} class="border-b border-soft py-2 no-underline {active(href) ? 'font-medium text-heading' : 'text-link'}">{label}</Link>
                {/each}
                {#if user}
                    <Link href="/favorites" class="border-b border-soft py-2 text-link no-underline">Saved plates</Link>
                    <button class="py-2 text-left text-link" onclick={() => router.post("/logout")}>Sign out</button>
                {:else}
                    <Link href="/login" class="py-2 text-link no-underline">Sign in</Link>
                {/if}
            </div>
        </nav>
    {/if}

    {#if flash.success || flash.error}
        <div class="mx-auto mt-4 w-full max-w-6xl px-4 sm:px-6">
            <div class="rounded-[2px] border-l-4 px-4 py-2.5 text-sm {flash.error ? 'border-denied bg-[#fbeaea] text-[#7a0010]' : 'border-approved bg-[#eef5e6] text-[#33520f]'}" role="status">
                {flash.success || flash.error}
            </div>
        </div>
    {/if}

    <main class="flex-1">
        {@render children()}
    </main>

    <footer class="mt-12 border-t border-line bg-wash text-sm text-muted">
        <div class="mx-auto grid max-w-6xl gap-3 px-4 py-6 sm:px-6">
            <div class="flex flex-wrap gap-x-5 gap-y-1">
                <Link href="/about" class="link">About</Link>
                <Link href="/sources" class="link">Sources</Link>
                <a href="/api/plates" class="link" data-native>API</a>
                <a href="https://github.com/rjindael/dmvgallery" class="link">Source code</a>
            </div>
            <p>
                All records were obtained through public records requests to state motor vehicle agencies. This site is not affiliated with
                or endorsed by any state government or DMV.
            </p>
        </div>
    </footer>
</div>
