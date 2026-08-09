<script>
    import { Link } from "circus"

    let { overview } = $props()
</script>

<div class="page max-w-3xl">
    <h1 class="title">About</h1>
    <div class="mt-4 space-y-4 leading-relaxed">
        <p>
            Every state allows drivers to request a personalized license plate, and every state reviews those requests before issuing them.
            Applications that are found to be offensive, misleading or otherwise unsuitable are denied, and some states keep lists of
            configurations that may never be issued. These records are subject to state public records laws.
        </p>
        <p>
            DMV Gallery collects the records that have been released and makes them searchable. It currently holds
            {overview.plates.toLocaleString()} records from {overview.states} states. It grew out of
            <a href="https://github.com/rjindael/ca-dmv-bot" class="link">ca-dmv-bot</a>, which published California's review committee
            records one at a time.
        </p>
        <p>
            The amount of detail varies by state. California's records include the applicant's explanation of the plate and the reviewer's
            comments. Most other states release a list of configurations, sometimes with a date or a reason code.
        </p>

        <h2 class="h2 pt-2">Methodology</h2>
        <p>
            Each release (spreadsheets, CSV and text files, and PDFs) is downloaded, parsed and loaded into a database. Releases are checked
            weekly and re-imported only when the file or the parser changes. Every release is listed on the
            <Link href="/sources" class="link">Sources</Link> page with a link to the original file.
        </p>

        <h2 class="h2 pt-2">Plate images</h2>
        <p>
            Plates are drawn on the design that was being issued in the year of the application, using images of blank plates and typefaces
            that match the state's embossing dies. The California typeface was created for ca-dmv-bot by Ethel (staralga).
        </p>

        <h2 class="h2 pt-2">Data access</h2>
        <p>The data is available as JSON at the following endpoints:</p>
        <ul class="list-disc space-y-1 pl-6 font-mono text-sm">
            <li>/api/plates</li>
            <li>/api/plates/random</li>
            <li>/api/check?q=…</li>
            <li>/api/stats</li>
        </ul>

        <h2 class="h2 pt-2">Submitting records</h2>
        <p>
            If you have received a public records response that is not included here, please open an issue on
            <a href="https://github.com/rjindael/dmvgallery" class="link">GitHub</a> and attach the files.
        </p>

        <p class="border-t border-line pt-4 text-sm text-muted">
            This site is not affiliated with or endorsed by any state government or motor vehicle agency.
        </p>
    </div>
</div>
