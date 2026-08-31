<script>
    import { Link } from "circus"

    let { overview } = $props()
</script>

<div class="page max-w-3xl">
    <h1 class="title">About</h1>
    <div class="mt-4 space-y-4 leading-relaxed">
        <p>
            Every state lets drivers pay for a personalized plate, and every state has someone who reads the requests before they're
            issued. Plates that come across as offensive or misleading get turned down, and some states keep a standing list of plates
            they'll never issue. Those decisions are public records.
        </p>
        <p>
            DMV Gallery puts the released records in one place. Right now that's {overview.plates.toLocaleString()} plates from
            {overview.states} states. It started as <a href="https://github.com/rjindael/ca-dmv-bot" class="link">ca-dmv-bot</a>, which
            posted California's review committee records one at a time.
        </p>
        <p>
            How much detail you get depends on the state. California's records include what the applicant said the plate means and what
            the reviewer wrote back. Most other states only release the list of plates, sometimes with a date or a reason code.
        </p>

        <h2 class="h2 pt-2">How it works</h2>
        <p>
            Each release, whether it's a spreadsheet, a CSV or text file, or a PDF, gets downloaded, parsed and loaded into a database. The
            releases are checked again every week and only re-imported when the file or the parser changes. You can find every one of
            them, with a link to the original file, on the <Link href="/sources" class="link">Sources</Link> page.
        </p>

        <h2 class="h2">Plate images</h2>
        <p>
            Each plate is drawn on the design the state was issuing in the year it was requested, using photos of blank plates and
            typefaces that match the state's dies. The California typeface was made for ca-dmv-bot by Ethel (staralga).
        </p>

        <h2 class="h2">API</h2>
        <p>The data is available as JSON:</p>
        <ul class="list-disc space-y-1 pl-6 font-mono text-sm">
            <li>/api/plates</li>
            <li>/api/plates/random</li>
            <li>/api/check?q=…</li>
            <li>/api/stats</li>
        </ul>

        <h2 class="h2">Send us records</h2>
        <p>
            If you've gotten a public records response that isn't here yet, open an issue on
            <a href="https://github.com/rjindael/dmvgallery" class="link">GitHub</a> and attach the files.
        </p>

        <p class="border-t border-line pt-4 text-sm text-muted">
            DMV Gallery isn't affiliated with or endorsed by any state government or DMV.
        </p>
    </div>
</div>
