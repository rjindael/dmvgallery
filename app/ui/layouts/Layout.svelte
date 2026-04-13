<script>
    import { Link, page, router } from "circus"

    let { children } = $props()
    let user = $derived(page.props.auth?.user)
    let flash = $derived(page.props.flash ?? {})
</script>

<div class="min-h-screen bg-stone-50 text-stone-800">
    <header class="border-b border-stone-200 bg-white">
        <nav class="mx-auto flex max-w-5xl items-center gap-6 px-6 py-4">
            <Link href="/" class="text-lg font-bold">🎪 {page.props.app?.name}</Link>
            <div class="ml-auto flex items-center gap-4 text-sm">
                {#if user}
                    <span class="text-stone-500">{user.name}</span>
                    <button class="hover:underline" onclick={() => router.post("/logout")}>Log out</button>
                {:else}
                    <Link href="/login" class="hover:underline">Log in</Link>
                    <Link href="/register" class="rounded bg-rose-600 px-3 py-1.5 text-white hover:bg-rose-700">Sign up</Link>
                {/if}
            </div>
        </nav>
    </header>

    {#if flash.success}
        <div class="mx-auto mt-4 max-w-5xl px-6">
            <div class="rounded border border-emerald-200 bg-emerald-50 px-4 py-2 text-emerald-800">{flash.success}</div>
        </div>
    {/if}

    <main class="mx-auto max-w-5xl px-6 py-10">
        {@render children()}
    </main>
</div>
