<script>
    import { Link, useForm } from "circus"
    import Field from "../../components/Field.svelte"

    let { registration = "open", invite = "" } = $props()

    const form = useForm({ name: "", email: "", password: "", password_confirmation: "", invite })

    function submit(e) {
        e.preventDefault()
        form.post("/register", { onFinish: () => form.reset("password", "password_confirmation") })
    }
</script>

{#if registration === "closed"}
    <div class="panel mx-auto my-12 max-w-sm">
        <div class="panel-head">Create an account</div>
        <div class="panel-body space-y-3">
            <p>Registration is closed.</p>
            <p class="text-sm">Already have an account? <Link href="/login" class="link">Sign in</Link>.</p>
        </div>
    </div>
{:else}
    <form onsubmit={submit} class="panel mx-auto my-12 max-w-sm">
        <div class="panel-head">Create an account</div>
        <div class="panel-body space-y-4">
            {#if registration === "invite"}
                <Field label="Invite code" name="invite" bind:value={form.data.invite} error={form.errors.invite} autocomplete="off" />
            {/if}
            <Field label="Name" name="name" bind:value={form.data.name} error={form.errors.name} autocomplete="name" />
            <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
            <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="new-password" />
            <Field label="Confirm password" name="password_confirmation" type="password" bind:value={form.data.password_confirmation} autocomplete="new-password" />
            <button disabled={form.processing} class="btn btn-primary w-full">Create account</button>
            <p class="text-sm">Already have an account? <Link href="/login" class="link">Sign in</Link>.</p>
        </div>
    </form>
{/if}
