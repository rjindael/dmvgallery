<script>
    import { Link } from "circus"

    let { status, message } = $props()
</script>

<div class="py-24 text-center">
    <p class="text-7xl font-black text-rose-600">{status}</p>
    <p class="mt-4 text-lg text-stone-500">{message}</p>
    <Link href="/" class="mt-8 inline-block text-rose-600 hover:underline">Back home</Link>
</div>
