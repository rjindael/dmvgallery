<script>
    import { Link } from "circus"

    let { overview } = $props()
</script>

<div class="mx-auto max-w-3xl px-4 py-12 sm:px-6">
    <h1 class="font-plate text-4xl font-semibold text-white uppercase">About</h1>
    <div class="mt-6 space-y-5 text-lg leading-relaxed text-zinc-300">
        <p>
            Every state lets you pay extra to put something personal on your license plate, and every state has someone whose job is to
            read those requests and decide whether <span class="font-plate tracking-wider text-white">BUTTFRT</span> is about a fart or a
            fort. When reporters and curious people file public records requests, the DMV has to hand over what it turned down.
        </p>
        <p>
            DMV Gallery started as a bot that posted California's rejected applications one at a time. This is the bigger version: every
            release we could find from across the country, {overview.plates.toLocaleString()} plates from {overview.states} states, in one
            place you can search, browse, argue with, and walk through in 3D.
        </p>
        <p>
            California's records are the good ones. They include what the applicant said the plate meant and what the reviewer wrote
            back, which is where most of the comedy lives. Other states mostly hand over a bare list of plates, sometimes with a date or a
            one-word reason.
        </p>
        <h2 class="pt-4 font-plate text-2xl font-semibold text-white uppercase">How it works</h2>
        <p>
            A scraper downloads each release (spreadsheets, CSVs, text files and PDFs), pulls the plates out and loads them into Postgres.
            It runs weekly and only re-imports a release if the file or the parser changed. The full list lives on the
            <Link href="/sources" class="text-amber-400 hover:underline">sources page</Link>.
        </p>
        <p>
            There's a public JSON API at <code class="rounded bg-white/10 px-1.5 text-base">/api/plates</code>,
            <code class="rounded bg-white/10 px-1.5 text-base">/api/plates/random</code>,
            <code class="rounded bg-white/10 px-1.5 text-base">/api/check?q=…</code> and
            <code class="rounded bg-white/10 px-1.5 text-base">/api/stats</code>. Please be gentle with it.
        </p>
        <h2 class="pt-4 font-plate text-2xl font-semibold text-white uppercase">Got records?</h2>
        <p>
            If you've gotten a response from a DMV that isn't here, open an issue on
            <a href="https://github.com/rjindael/dmvgallery" class="text-amber-400 hover:underline">GitHub</a> with the files and we'll
            write a parser for it.
        </p>
        <p class="text-base text-zinc-500">
            Plate designs are rough approximations for fun, not the real state artwork. Nothing here is affiliated with any DMV.
        </p>
    </div>
</div>
