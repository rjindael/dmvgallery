<script>
    import { Link, page, router } from "circus"
    import Plate from "../components/Plate.svelte"
    import { stateInfo } from "../lib/plate.js"

    let { mode, plate = null, guess = null, crowd = null, score, players = null } = $props()

    let busy = $state(false)
    let info = $derived(plate ? stateInfo(page.props.stateMap, plate.state_code) : null)
    let accuracy = $derived(score.played ? Math.round((score.correct / score.played) * 100) : null)

    function vote(denied) {
        if (busy) return
        busy = true
        router.post(`/play/${plate.id}`, { denied }, { onFinish: () => (busy = false) })
    }

    function next() {
        router.get("/play")
    }

    function keys(e) {
        if (e.target.closest("input, textarea")) return
        if (mode === "guess" && (e.key === "a" || e.key === "ArrowLeft")) vote(false)
        if (mode === "guess" && (e.key === "d" || e.key === "ArrowRight")) vote(true)
        if (mode === "reveal" && (e.key === "Enter" || e.key === " ")) {
            e.preventDefault()
            next()
        }
    }
</script>

<svelte:window onkeydown={keys} />

<div class="mx-auto max-w-3xl px-4 py-10 sm:px-6">
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="font-plate text-4xl font-semibold text-white uppercase">You're the DMV</h1>
            <p class="mt-1 text-zinc-400">Real applications, real explanations. Approve or deny, then see what the state actually did.</p>
        </div>
        <div class="ticket flex gap-4 rounded-lg border border-white/10 bg-white/[.03] px-4 py-2 font-mono text-sm">
            <span>Score <b class="text-white">{score.correct}/{score.played}</b></span>
            <span>Streak <b class="text-amber-400">{score.streak}</b></span>
            <span class="hidden sm:inline">Best <b class="text-white">{score.best}</b></span>
        </div>
    </div>

    {#if mode === "done"}
        <div class="mt-16 text-center text-zinc-300">
            <p class="text-2xl">You've reviewed every application we have. The state should be paying you.</p>
            <Link href="/plates?story=1" class="mt-6 inline-block text-amber-400 hover:underline">Read through them instead →</Link>
        </div>
    {:else if plate}
        <div class="relative mt-10 rounded-2xl border border-white/10 bg-gradient-to-b from-white/[.05] to-transparent p-6 sm:p-10">
            <div class="text-center text-xs tracking-widest text-zinc-500 uppercase">
                Application · {info.name}{plate.year ? ` · ${plate.year}` : ""}
            </div>
            <div class="relative mx-auto mt-5 max-w-md">
                <Plate text={plate.text} code={plate.state_code} year={plate.year} />
                {#if mode === "reveal"}
                    {@const denied = plate.status === "denied"}
                    <div class="stamp pointer-events-none absolute inset-0 flex items-center justify-center">
                        <span class="rounded-md border-4 px-4 py-1 font-plate text-5xl font-bold tracking-widest uppercase mix-blend-multiply"
                            style="color: {denied ? '#d7263d' : '#1f9d55'}; border-color: currentColor">{denied ? "Denied" : "Approved"}</span>
                    </div>
                {/if}
            </div>

            <div class="mt-8 rounded-xl bg-black/30 p-5">
                <div class="text-xs tracking-widest text-zinc-500 uppercase">Applicant says it means</div>
                <p class="mt-2 text-xl text-zinc-100">“{plate.customer_meaning}”</p>
            </div>

            {#if mode === "guess"}
                <div class="mt-8 grid grid-cols-2 gap-4">
                    <button disabled={busy} onclick={() => vote(false)}
                        class="rounded-xl border-2 border-emerald-500/60 py-4 font-plate text-2xl font-semibold tracking-wider text-emerald-300 uppercase transition hover:bg-emerald-500/10 disabled:opacity-50">
                        Approve
                    </button>
                    <button disabled={busy} onclick={() => vote(true)}
                        class="rounded-xl border-2 border-red-500/60 py-4 font-plate text-2xl font-semibold tracking-wider text-red-300 uppercase transition hover:bg-red-500/10 disabled:opacity-50">
                        Deny
                    </button>
                </div>
                <p class="mt-3 text-center text-xs text-zinc-500">Keyboard: A / ← approve, D / → deny</p>
            {:else}
                <div class="mt-6 text-center text-xl font-semibold {guess.correct ? 'text-emerald-300' : 'text-red-300'}">
                    {guess.correct ? "You called it." : `Nope. You said ${guess.denied ? "deny" : "approve"}.`}
                </div>
                {#if plate.reviewer_comments}
                    <div class="mt-5 rounded-xl border border-amber-400/20 bg-amber-400/[.04] p-5">
                        <div class="text-xs tracking-widest text-amber-400/80 uppercase">Reviewer's note</div>
                        <p class="mt-2 text-lg text-zinc-100">“{plate.reviewer_comments}”</p>
                    </div>
                {/if}
                {#if plate.reason}
                    <p class="mt-3 text-sm text-zinc-400">Flagged for: {plate.reason}</p>
                {/if}
                {#if crowd?.guesses}
                    {@const pct = Math.round((crowd.denied / crowd.guesses) * 100)}
                    <div class="mt-6">
                        <div class="flex h-2.5 overflow-hidden rounded-full bg-white/5">
                            <div class="bg-[#338ced]" style="width: {pct}%"></div>
                            <div class="ml-[2px] flex-1 bg-[#00a888]"></div>
                        </div>
                        <div class="mt-1.5 flex justify-between text-xs text-zinc-400">
                            <span>{pct}% of players denied</span><span>{crowd.guesses.toLocaleString()} votes</span>
                        </div>
                    </div>
                {/if}
                <div class="mt-8 flex flex-wrap justify-center gap-3">
                    <button onclick={next} class="rounded-lg bg-amber-400 px-6 py-2.5 font-semibold text-zinc-900 hover:bg-amber-300">Next application →</button>
                    <Link href="/plates/{plate.id}" class="rounded-lg border border-white/15 px-4 py-2.5 hover:bg-white/10">Open the file</Link>
                </div>
            {/if}
        </div>
        {#if players?.guesses}
            <p class="mt-6 text-center text-sm text-zinc-500">
                {players.players.toLocaleString()} people have made {players.guesses.toLocaleString()} calls so far, and they're right {players.accuracy}% of the time.
                {#if accuracy !== null}You're at {accuracy}%.{/if}
            </p>
        {/if}
    {/if}
</div>
