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
    <div class="mx-auto max-w-sm space-y-3 rounded-lg border border-stone-200 bg-white p-6">
        <h1 class="text-xl font-semibold">Sign ups are closed</h1>
        <p class="text-stone-600">New accounts aren't being made right now.</p>
        <p class="text-sm text-stone-500">Have an account? <Link href="/login" class="text-rose-600 hover:underline">Log in</Link></p>
    </div>
{:else}
    <form onsubmit={submit} class="mx-auto max-w-sm space-y-4 rounded-lg border border-stone-200 bg-white p-6">
        <h1 class="text-xl font-semibold">Create an account</h1>
        {#if registration === "invite"}
            <Field label="Invite code" name="invite" bind:value={form.data.invite} error={form.errors.invite} autocomplete="off" />
        {/if}
        <Field label="Name" name="name" bind:value={form.data.name} error={form.errors.name} autocomplete="name" />
        <Field label="Email" name="email" type="email" bind:value={form.data.email} error={form.errors.email} autocomplete="email" />
        <Field label="Password" name="password" type="password" bind:value={form.data.password} error={form.errors.password} autocomplete="new-password" />
        <Field label="Confirm password" name="password_confirmation" type="password" bind:value={form.data.password_confirmation} autocomplete="new-password" />
        <button disabled={form.processing} class="w-full rounded bg-rose-600 py-2 font-medium text-white hover:bg-rose-700 disabled:opacity-50">
            Sign up
        </button>
        <p class="text-center text-sm text-stone-500">Have an account? <Link href="/login" class="text-rose-600 hover:underline">Log in</Link></p>
    </form>
{/if}
