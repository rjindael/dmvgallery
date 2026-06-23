<script>
    import { Link, page, router } from "circus"

    let { children } = $props()
    let user = $derived(page.props.auth?.user)
    let flash = $derived(page.props.flash ?? {})
    let menu = $state(false)
    let q = $state("")

    const nav = [
        ["/plates", "Browse"],
        ["/states", "States"],
        ["/play", "Play"],
        ["/check", "Check a plate"],
        ["/wall", "The Wall"],
        ["/stats", "Stats"],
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
    <header class="sticky top-0 z-40 border-b border-white/5 bg-asphalt/85 backdrop-blur">
        <nav class="mx-auto flex max-w-7xl items-center gap-4 px-4 py-3 sm:px-6">
            <Link href="/" class="flex shrink-0 items-center gap-2">
                <span class="rounded-[5px] border-2 border-amber-400 bg-zinc-900 px-1.5 font-plate text-lg leading-6 font-semibold tracking-widest text-amber-400">DMV</span>
                <span class="font-plate text-lg tracking-wide text-zinc-100 uppercase">Gallery</span>
            </Link>
            <div class="hidden items-center gap-1 text-sm lg:flex">
                {#each nav as [href, label]}
                    <Link {href} class="rounded-md px-3 py-1.5 transition {active(href) ? 'bg-white/10 text-white' : 'text-zinc-400 hover:text-white'}">{label}</Link>
                {/each}
            </div>
            <form onsubmit={search} class="ml-auto hidden md:block">
                <input bind:value={q} type="search" placeholder="Search plates…" aria-label="Search plates"
                    class="w-48 rounded-md border border-white/10 bg-white/5 px-3 py-1.5 text-sm placeholder:text-zinc-500 focus:w-64 focus:border-amber-400/60 focus:outline-none transition-all" />
            </form>
            <div class="hidden items-center gap-3 text-sm md:flex">
                {#if user}
                    <Link href="/favorites" class="text-zinc-400 hover:text-white">★ {user.name}</Link>
                    <button class="text-zinc-500 hover:text-white" onclick={() => router.post("/logout")}>Log out</button>
                {:else}
                    <Link href="/login" class="text-zinc-400 hover:text-white">Log in</Link>
                {/if}
            </div>
            <button class="ml-auto rounded-md p-2 text-zinc-300 hover:bg-white/10 md:ml-0 lg:hidden" onclick={() => (menu = !menu)}
                aria-label="Menu" aria-expanded={menu}>
                <svg viewBox="0 0 24 24" class="size-5" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
            </button>
        </nav>
        {#if menu}
            <div class="border-t border-white/5 px-4 pb-4 lg:hidden">
                <form onsubmit={search} class="mt-3 md:hidden">
                    <input bind:value={q} type="search" placeholder="Search plates…" aria-label="Search plates"
                        class="w-full rounded-md border border-white/10 bg-white/5 px-3 py-2 text-sm" />
                </form>
                <div class="mt-2 grid grid-cols-2 gap-1 text-sm">
                    {#each nav as [href, label]}
                        <Link {href} class="rounded-md px-3 py-2 {active(href) ? 'bg-white/10 text-white' : 'text-zinc-400'}">{label}</Link>
                    {/each}
                    {#if user}
                        <Link href="/favorites" class="rounded-md px-3 py-2 text-zinc-400">★ Favorites</Link>
                        <button class="rounded-md px-3 py-2 text-left text-zinc-400" onclick={() => router.post("/logout")}>Log out</button>
                    {:else}
                        <Link href="/login" class="rounded-md px-3 py-2 text-zinc-400">Log in</Link>
                    {/if}
                </div>
            </div>
        {/if}
    </header>

    {#if flash.success || flash.error}
        <div class="mx-auto mt-4 w-full max-w-7xl px-4 sm:px-6">
            <div class="rounded-lg border px-4 py-2 text-sm {flash.error ? 'border-red-500/30 bg-red-500/10 text-red-200' : 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'}">
                {flash.success || flash.error}
            </div>
        </div>
    {/if}

    <main class="flex-1">
        {@render children()}
    </main>

    <footer class="border-t border-white/5 py-8 text-sm text-zinc-500">
        <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 sm:px-6">
            <p>Every plate here comes from a public records request. <Link href="/sources" class="text-zinc-300 hover:underline">See the sources</Link>.</p>
            <div class="flex gap-4">
                <Link href="/about" class="hover:text-zinc-300">About</Link>
                <a href="/api/plates" class="hover:text-zinc-300" data-native>API</a>
                <a href="https://github.com/rjindael/dmvgallery" class="hover:text-zinc-300">GitHub</a>
            </div>
        </div>
    </footer>
</div>
