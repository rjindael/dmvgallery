<script>
    import { theme, toggleTheme } from "../lib/theme.svelte.js"

    let { class: klass = "" } = $props()
</script>

<button type="button" onclick={toggleTheme} class={klass} aria-pressed={theme.dark} title={theme.dark ? "Light mode" : "Dark mode"}
    aria-label={theme.dark ? "Switch to light mode" : "Switch to dark mode"}>
    {#if theme.dark}
        <svg viewBox="0 0 24 24" class="size-[18px]" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <circle cx="12" cy="12" r="4.5" />
            <path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" />
        </svg>
    {:else}
        <svg viewBox="0 0 24 24" class="size-[18px]" fill="currentColor" aria-hidden="true">
            <path d="M20.5 14.6A8.5 8.5 0 0 1 9.4 3.5a8.5 8.5 0 1 0 11.1 11.1z" />
        </svg>
    {/if}
</button>
