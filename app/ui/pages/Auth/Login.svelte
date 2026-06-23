<script>
    import { Link, useForm } from "circus"
    import Field from "../../components/Field.svelte"

    const form = useForm({ email: "", password: "" })

    function submit(e) {
        e.preventDefault()
        form.post("/login", { onFinish: () => form.reset("password") })
    }
</script>

<form onsubmit={submit} class="mx-auto my-16 max-w-sm space-y-4 rounded-xl border border-white/10 bg-white/[.03] p-6">
    <h1 class="font-plate text-2xl font-semibold text-white uppercase">Log in</h1>
    <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
    <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="current-password" />
    <button disabled={form.processing} class="w-full rounded-md bg-amber-400 py-2 font-semibold text-zinc-900 hover:bg-amber-300 disabled:opacity-50">
        Log in
    </button>
    <p class="text-center text-sm text-zinc-400">No account? <Link href="/register" class="text-amber-400 hover:underline">Sign up</Link></p>
</form>
