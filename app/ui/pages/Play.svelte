<script>
    import { Link, page, router } from "circus"
    import Plate from "../components/Plate.svelte"
    import StatusBadge from "../components/StatusBadge.svelte"
    import { plateText, stateInfo } from "../lib/plate.js"

    let { mode, plate = null, guess = null, crowd = null, score, players = null, leaders = [] } = $props()
    let user = $derived(page.props.auth?.user)

    let busy = $state(false)
    let info = $derived(plate ? stateInfo(page.props.stateMap, plate.state_code) : null)
    let agency = $derived(plate ? page.props.stateMap[plate.state_code]?.agency ?? info.name : null)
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
        if (e.target.closest("input, textarea, select")) return
        if (mode === "guess" && (e.key === "a" || e.key === "ArrowLeft")) vote(false)
        if (mode === "guess" && (e.key === "d" || e.key === "ArrowRight")) vote(true)
        if (mode === "reveal" && (e.key === "Enter" || e.key === " ")) {
            e.preventDefault()
            next()
        }
    }
</script>

<svelte:window onkeydown={keys} />

<div class="page max-w-3xl">
    <h1 class="title">Review Game</h1>
    <p class="lede">
        Practice your reviewing skills by approving or denying actual applications and compete with other users to be the best!
    </p>

    <dl class="mt-4 flex flex-wrap gap-x-8 gap-y-1 border-y border-line py-2 text-sm">
        <div class="flex gap-2"><dt class="text-muted">Correct</dt><dd class="font-medium">{score.correct} of {score.played}</dd></div>
        <div class="flex gap-2"><dt class="text-muted">Current streak</dt><dd class="font-medium">{score.streak}</dd></div>
        <div class="flex gap-2"><dt class="text-muted">Best streak</dt><dd class="font-medium">{score.best}</dd></div>
    </dl>

    {#if mode === "done"}
        <p class="mt-8">You've gone through every application with an explanation. <Link href="/plates?story=1" class="link">Browse them here</Link>.</p>
    {:else if plate}
        <section class="panel mt-6">
            <div class="panel-head">Application · {info.name}{plate.year ? `, ${plate.year}` : ""}</div>
            <div class="panel-body">
                <div class="mx-auto max-w-sm"><Plate text={plate.text} code={plate.state_code} year={plate.year} /></div>
                <table class="record mt-5">
                    <tbody>
                        <tr><th scope="row">Requested plate</th><td class="font-mono font-medium">{plateText(plate.text, plate.state_code)}</td></tr>
                        <tr><th scope="row">Applicant said</th><td>{plate.customer_meaning}</td></tr>
                        {#if mode === "reveal"}
                            <tr><th scope="row">Your decision</th><td>{guess.denied ? "Deny" : "Approve"}</td></tr>
                            <tr><th scope="row">Agency decision</th><td><StatusBadge status={plate.status} /></td></tr>
                            {#if plate.reviewer_comments}<tr><th scope="row">Reviewer wrote</th><td>{plate.reviewer_comments}</td></tr>{/if}
                            {#if plate.reason}<tr><th scope="row">Reason</th><td>{plate.reason}</td></tr>{/if}
                        {/if}
                    </tbody>
                </table>

                {#if mode === "guess"}
                    <div class="mt-5 grid grid-cols-2 gap-3">
                        <button disabled={busy} onclick={() => vote(false)} class="btn h-12 text-base">Approve</button>
                        <button disabled={busy} onclick={() => vote(true)} class="btn h-12 text-base">Deny</button>
                    </div>
                    <p class="mt-2 text-center text-xs text-muted">Keyboard: A or ← to approve, D or → to deny.</p>
                {:else}
                    <p class="mt-4 border-l-4 px-3 py-2 {guess.correct ? 'border-approved bg-approved-wash' : 'border-denied bg-denied-wash'}" role="status">
                        {#if guess.correct}
                            You made the same call as the {agency}.
                        {:else}
                            The {agency} {plate.status === "denied" ? "denied" : "approved"} this one.
                        {/if}
                    </p>
                    {#if crowd?.guesses}
                        {@const pct = Math.round((crowd.denied / crowd.guesses) * 100)}
                        <p class="mt-3 text-sm text-muted">
                            {pct}% of {crowd.guesses.toLocaleString()} players would have denied it.
                        </p>
                    {/if}
                    <div class="mt-5 flex flex-wrap gap-2">
                        <button onclick={next} class="btn btn-primary">Next application</button>
                        <Link href="/plates/{plate.id}" class="btn">Full record</Link>
                    </div>
                {/if}
            </div>
        </section>
        {#if players?.guesses}
            <p class="mt-4 text-sm text-muted">
                {players.players.toLocaleString()} people have made {players.guesses.toLocaleString()} decisions so far and guessed the state's
                decision correctly {players.accuracy}% of the time.{#if accuracy !== null}{" "}You're at {accuracy}% accuracy.{/if}
            </p>
        {/if}
    {/if}

    <section class="panel mt-8">
        <div class="panel-head">Leaderboard</div>
        <div class="panel-body">
            {#if leaders.length}
                <table class="table">
                    <thead><tr><th class="w-10">#</th><th>Player</th><th class="text-right">Correct</th><th class="text-right">Accuracy</th></tr></thead>
                    <tbody>
                        {#each leaders as l, i}
                            <tr class={user && l.name === user.name ? "bg-highlight font-medium" : ""}>
                                <td>{i + 1}</td><td>{l.name}</td><td class="text-right">{l.correct.toLocaleString()} of {l.calls.toLocaleString()}</td><td class="text-right">{l.accuracy}%</td>
                            </tr>
                        {/each}
                    </tbody>
                </table>
            {:else}
                <p class="text-sm">Nobody's on the board yet. Ten decisions gets you on it.</p>
            {/if}
            {#if !user}
                <p class="mt-3 text-sm text-muted"><Link href="/login" class="link">Sign in</Link> to show up on the leaderboard.</p>
            {/if}
        </div>
    </section>
</div>
