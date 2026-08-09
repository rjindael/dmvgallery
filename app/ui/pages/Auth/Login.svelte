<script>
    import { Link, useForm } from "circus"
    import Field from "../../components/Field.svelte"

    const form = useForm({ email: "", password: "" })

    function submit(e) {
        e.preventDefault()
        form.post("/login", { onFinish: () => form.reset("password") })
    }
</script>

<form onsubmit={submit} class="panel mx-auto my-12 max-w-sm">
    <div class="panel-head">Sign in</div>
    <div class="panel-body space-y-4">
        <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
        <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="current-password" />
        <button disabled={form.processing} class="btn btn-primary w-full">Sign in</button>
        <p class="text-sm">Do not have an account? <Link href="/register" class="link">Create one</Link>.</p>
    </div>
</form>
