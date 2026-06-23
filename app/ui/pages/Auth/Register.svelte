<script>
    import { Link, useForm } from "circus"
    import Field from "../../components/Field.svelte"

    const form = useForm({ name: "", email: "", password: "", password_confirmation: "" })

    function submit(e) {
        e.preventDefault()
        form.post("/register", { onFinish: () => form.reset("password", "password_confirmation") })
    }
</script>

<form onsubmit={submit} class="mx-auto my-16 max-w-sm space-y-4 rounded-xl border border-white/10 bg-white/[.03] p-6">
    <h1 class="font-plate text-2xl font-semibold text-white uppercase">Create an account</h1>
    <Field label="Name" name="name" bind:value={form.data.name} error={form.errors.name} autocomplete="name" />
    <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
    <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="new-password" />
    <Field label="Confirm password" name="password_confirmation" type="password" bind:value={form.data.password_confirmation} autocomplete="new-password" />
    <button disabled={form.processing} class="w-full rounded-md bg-amber-400 py-2 font-semibold text-zinc-900 hover:bg-amber-300 disabled:opacity-50">
        Sign up
    </button>
    <p class="text-center text-sm text-zinc-400">Have an account? <Link href="/login" class="text-amber-400 hover:underline">Log in</Link></p>
</form>
