<script>
    import { Link } from "circus"
    import Plate from "../components/Plate.svelte"

    let { status, message } = $props()
</script>

<div class="mx-auto max-w-md px-4 py-24 text-center">
    <div class="-rotate-3"><Plate text={`ERR ${status}`} code="CA" stamp="denied" /></div>
    <p class="mt-8 text-lg text-zinc-300">{status === 404 ? "This plate was never issued." : message}</p>
    <Link href="/" class="mt-6 inline-block text-amber-400 hover:underline">Back to the lobby</Link>
</div>
