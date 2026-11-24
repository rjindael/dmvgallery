<script>
    let { overview } = $props()
</script>

<div class="page max-w-3xl">
    <h1 class="title">About</h1>
    <div class="mt-4 space-y-4 leading-relaxed">
        <p>
            In the United States of America, each state allows drivers to pay for a personalized license plate for their automobile, with each state having someone review each request submitted. Plates that come across as offensive or misleading get denied, and some states keep a standing list of plates that are banned or otherwise restricted. Oftentimes, those decisions are released as public records following a request, making them available for public scrutiny.
        </p>
        <p>
            DMV Gallery is a website to compile all of those released records into a publicly accessible database. Currently, we have {overview.plates.toLocaleString()} plates from
            {overview.states} states. It originally started as <a href="https://github.com/rjindael/ca-dmv-bot" class="link">ca-dmv-bot</a>, which
            posted California's review committee records one at a time on social media channels.
        </p>

        <h2 class="h2">API</h2>
        <p>The data is available as JSON:</p>
        <ul class="list-disc space-y-1 pl-6 font-mono text-sm">
            <li>/api/plates</li>
            <li>/api/plates/random</li>
            <li>/api/check?q=...</li>
            <li>/api/stats</li>
        </ul>

        <h2 class="h2">Help</h2>
        <p>
            If you'd like to help out, feel free to check our <a href="https://github.com/rjindael/dmvgallery" class="link">GitHub</a> to find public records requests templates, and open issues or pull requests to contribute new features, bug fixes, or other improvements. Thank you for your support!
        </p>

        <p class="border-t border-line pt-4 text-sm text-muted">
            DMV Gallery isn't affiliated with, operated by, or otherwise endorsed by any state government or DMV.
        </p>
    </div>
</div>
