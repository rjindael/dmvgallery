<script>
    import { Link, useForm } from "circus"
    import Field from "../../components/Field.svelte"

    const form = useForm({ name: "", email: "", password: "", password_confirmation: "" })

    function submit(e) {
        e.preventDefault()
        form.post("/register", { onFinish: () => form.reset("password", "password_confirmation") })
    }
</script>

<form onsubmit={submit} class="panel mx-auto my-12 max-w-sm">
    <div class="panel-head">Create an account</div>
    <div class="panel-body space-y-4">
        <Field label="Name" name="name" bind:value={form.data.name} error={form.errors.name} autocomplete="name" />
        <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
        <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="new-password" />
        <Field label="Confirm password" name="password_confirmation" type="password" bind:value={form.data.password_confirmation} autocomplete="new-password" />
        <button disabled={form.processing} class="btn btn-primary w-full">Create account</button>
        <p class="text-sm">Already have an account? <Link href="/login" class="link">Sign in</Link>.</p>
    </div>
</form>
