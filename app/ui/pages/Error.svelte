<script>
    import { Link } from "circus"

    let { status, message } = $props()
</script>

<div class="page max-w-2xl">
    <h1 class="title">{status === 404 ? "Page not found" : `Error ${status}`}</h1>
    <p class="mt-2">{status === 404 ? "The page or record you requested does not exist." : message}</p>
    <p class="mt-4"><Link href="/" class="link">Return to the home page</Link> or <Link href="/plates" class="link">search records</Link>.</p>
</div>
