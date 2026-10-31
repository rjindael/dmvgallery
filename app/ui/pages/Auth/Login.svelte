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

<form onsubmit={submit} class="panel mx-auto my-12 max-w-sm">
    <div class="panel-head">Sign in</div>
    <div class="panel-body space-y-4">
        <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
        <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="current-password" />
        <button disabled={form.processing} class="btn btn-primary w-full">Sign in</button>
        {#if registration === "open"}
            <p class="text-sm">No account yet? <Link href="/register" class="link">Create one</Link>.</p>
        {:else if registration === "invite"}
            <p class="text-sm">Have an invite? <Link href="/register" class="link">Create an account</Link>.</p>
        {/if}
    </div>
</form>
