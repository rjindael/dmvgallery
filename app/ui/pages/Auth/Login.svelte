<script>
    import { Link, useForm } from "circus"
    import Field from "../../components/Field.svelte"

    let { registration = "open" } = $props()

    const form = useForm({ email: "", password: "" })

    function submit(e) {
        e.preventDefault()
        form.post("/login", { onFinish: () => form.reset("password") })
    }
</script>

<form onsubmit={submit} class="mx-auto max-w-sm space-y-4 rounded-lg border border-stone-200 bg-white p-6">
    <h1 class="text-xl font-semibold">Log in</h1>
    <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
    <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="current-password" />
    <button disabled={form.processing} class="w-full rounded bg-rose-600 py-2 font-medium text-white hover:bg-rose-700 disabled:opacity-50">
        Log in
    </button>
    {#if registration !== "closed"}
        <p class="text-center text-sm text-stone-500">No account? <Link href="/register" class="text-rose-600 hover:underline">Sign up</Link></p>
    {/if}
</form>
