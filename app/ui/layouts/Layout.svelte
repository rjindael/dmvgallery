<script>
    import { Link, page, router } from "circus"
    import ThemeToggle from "../components/ThemeToggle.svelte"
    import { plateEra, setPlateYear } from "../lib/era.svelte.js"
    import { DESIGN_YEARS } from "../lib/plate-styles.js"

    let { children } = $props()
    let user = $derived(page.props.auth?.user)
    let flash = $derived(page.props.flash ?? {})
    let menu = $state(false)
    let q = $state("")
    let code = $state("")
    let states = $derived(Object.values(page.props.stateMap ?? {}).filter(s => s.count > 0).sort((a, b) => a.code.localeCompare(b.code)))
    let stateNames = $derived(Object.fromEntries(states.map(s => [s.code, s.name])))

    const nav = [
        ["/plates", "Browse"],
        ["/states", "Map"],
        ["/check", "Lookup"],
        ["/stats", "Statistics"],
        ["/sources", "Data"],
        ["/wall", "Gallery"],
        ["/play", "Review Game"],
    ]

    function active(href) {
        return page.url === href || page.url.startsWith(href + "/") || page.url.startsWith(href + "?")
    }

    function search(e) {
        e.preventDefault()
        if (!q.trim()) return
        router.get("/plates", { q: q.trim(), state: code })
        q = ""
        menu = false
    }

    $effect(() => {
        // the state picker follows whatever state the current page is filtered to
        const u = new URL(page.url, "http://x")
        if (u.pathname === "/plates") code = u.searchParams.get("state") ?? ""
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
            <form onsubmit={search} class="ml-auto hidden md:flex" role="search">
                <input bind:value={q} type="search" placeholder="Search plate" aria-label="Search plate"
                    class="h-9 w-44 border border-[#555] bg-black px-3 text-sm text-white placeholder:text-[#999] focus:border-white focus:outline-none lg:w-52" />
                <select bind:value={code} aria-label="State" title={code ? stateNames[code] : "All states"}
                    class="h-9 w-[4.5rem] border border-l-0 border-[#555] bg-black px-1.5 text-sm text-white focus:border-white focus:outline-none">
                    <option value="">All</option>
                    {#each states as s}<option value={s.code} title={s.name}>{s.code}</option>{/each}
                </select>
                <button class="flex h-9 w-10 items-center justify-center border border-l-0 border-[#555] bg-[#222] text-white hover:bg-[#333]" aria-label="Search"><svg viewBox="0 0 24 24" class="size-[18px]" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="M15.5 15.5L21 21" /></svg></button>
            </form>
            <div class="hidden items-center gap-4 text-sm md:flex">
                {#if user}
                    {#if page.props.canInvite}<Link href="/invite" class="text-white no-underline hover:underline">Invite</Link>{/if}
                    <Link href="/favorites" class="text-white no-underline hover:underline">Saved plates</Link>
                    <button class="border border-[#555] px-3 py-1.5 hover:border-white" onclick={() => router.post("/logout")}>Sign out</button>
                {:else}
                    <Link href="/login" class="border border-[#555] px-3 py-1.5 text-white no-underline hover:border-white">Sign in</Link>
                {/if}
            </div>
            <button class="ml-auto border border-[#555] p-1.5 md:ml-0 lg:hidden" onclick={() => (menu = !menu)}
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
            <form onsubmit={search} class="flex pt-3 md:hidden" role="search">
                <input bind:value={q} type="search" placeholder="Search plate" aria-label="Search plate" class="input min-w-0 flex-1" />
                <select bind:value={code} aria-label="State" class="input w-[4.5rem] border-l-0 px-1.5">
                    <option value="">All</option>
                    {#each states as s}<option value={s.code}>{s.code}</option>{/each}
                </select>
                <button class="btn btn-primary border-l-0 px-3" aria-label="Search"><svg viewBox="0 0 24 24" class="size-[18px]" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="M15.5 15.5L21 21" /></svg></button>
            </form>
            <div class="mt-2 grid">
                {#each nav as [href, label]}
                    <Link {href} class="border-b border-soft py-2 no-underline {active(href) ? 'font-medium text-heading' : 'text-link'}">{label}</Link>
                {/each}
                {#if user}
                    {#if page.props.canInvite}<Link href="/invite" class="border-b border-soft py-2 text-link no-underline">Invite</Link>{/if}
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
            <div class="border-l-4 px-4 py-2.5 text-sm {flash.error ? 'border-denied bg-denied-wash text-ink' : 'border-approved bg-approved-wash text-ink'}" role="status">
                {flash.success || flash.error}
            </div>
        </div>
    {/if}

    <main class="flex-1">
        {@render children()}
    </main>

    <footer class="mt-12 border-t border-line bg-wash text-sm text-muted">
        <div class="mx-auto grid max-w-6xl gap-3 px-4 py-6 sm:px-6">
            <div class="flex flex-wrap items-center gap-x-5 gap-y-1">
                <ThemeToggle class="-ml-1 flex h-8 w-8 items-center justify-center text-link hover:text-link-dark" />
                <Link href="/about" class="link">About</Link>
                <Link href="/sources" class="link">Data</Link>
                <a href="/api/plates" class="link" data-native>API</a>
                <a href="https://github.com/rjindael/dmvgallery" class="link">Source code</a>
                <label class="ml-auto flex items-center gap-2">
                    Plate designs
                    <select class="input h-8 text-sm" value={plateEra.year ?? ""} onchange={e => setPlateYear(Number(e.currentTarget.value))}>
                        <option value="">As issued</option>
                        {#each DESIGN_YEARS as y}<option value={y}>As of {y}</option>{/each}
                    </select>
                </label>
            </div>
            <p>
                All records were obtained through public records requests to state motor vehicle agencies. This site is not affiliated with
                or endorsed by any state government or DMV.
            </p>
        </div>
    </footer>
</div>
