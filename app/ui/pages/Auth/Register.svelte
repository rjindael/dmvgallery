<script>
    import { Link, useForm } from "circus"
    import Field from "../../components/Field.svelte"

    const form = useForm({ name: "", email: "", password: "", password_confirmation: "" })

    function submit(e) {
        e.preventDefault()
        form.post("/register", { onFinish: () => form.reset("password", "password_confirmation") })
    }
</script>

<form onsubmit={submit} class="mx-auto max-w-sm space-y-4 rounded-lg border border-stone-200 bg-white p-6">
    <h1 class="text-xl font-semibold">Create an account</h1>
    <Field label="Name" name="name" bind:value={form.data.name} error={form.errors.name} autocomplete="name" />
    <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
    <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="new-password" />
    <Field label="Confirm password" name="password_confirmation" type="password" bind:value={form.data.password_confirmation} autocomplete="new-password" />
    <button disabled={form.processing} class="w-full rounded bg-rose-600 py-2 font-medium text-white hover:bg-rose-700 disabled:opacity-50">
        Sign up
    </button>
    <p class="text-center text-sm text-stone-500">Have an account? <Link href="/login" class="text-rose-600 hover:underline">Log in</Link></p>
</form>
