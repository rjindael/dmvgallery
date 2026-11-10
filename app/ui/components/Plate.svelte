<script>
    import { page } from "circus"
    import { eraFor, eraLayout, FONTS, H, layout, shade, SLOT_H, SLOT_W, SLOTS, stateInfo, W } from "../lib/plate.js"

    let { text, code, year = null, era = null, class: klass = "", title = null } = $props()

    let design = $derived(era && typeof era === "object" ? era : eraFor(code, year, era))
    let real = $derived(design ? eraLayout(text, design) : null)

    let info = $derived({ ...stateInfo(page.props.stateMap, code), code })
    let l = $derived(layout(text, info))
    let s = $derived(l.style)
    let id = $props.id()
</script>

<svg viewBox="0 0 {W} {H}" class="block h-auto w-full select-none {klass}" role="img" aria-label={title ?? `${text}, ${info.name} plate`}>
    <defs>
        <linearGradient id="bg-{id}" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color={s.bg} />
            <stop offset="1" stop-color={shade(s.bg, -0.08)} />
        </linearGradient>
        <filter id="emboss-{id}" x="-5%" y="-5%" width="110%" height="110%">
            <feDropShadow dx="0" dy="1.4" stdDeviation="0.6" flood-color="#000" flood-opacity=".28" />
        </filter>
    </defs>
    {#if design}
        <filter id="die-{id}" x="-5%" y="-10%" width="110%" height="120%">
            <feDropShadow dx="-0.5" dy="-0.6" stdDeviation="0.2" flood-color="#fff" flood-opacity=".7" result="lit" />
            <feDropShadow in="lit" dx="0.7" dy="1.1" stdDeviation="0.5" flood-color="#000" flood-opacity=".35" />
        </filter>
        <image href={design.image} x="0" y="0" width={W} height={H} preserveAspectRatio="none" />
        <text x={real.x} y={real.baseline} text-anchor="middle" fill={design.ink} font-family={`"${design.font}"`} font-size={real.size}
            textLength={real.squeeze} lengthAdjust="spacingAndGlyphs" filter="url(#die-{id})" style="white-space:pre">{real.text}</text>
    {:else}
        <rect x="1" y="1" width={W - 2} height={H - 2} rx="12" fill="url(#bg-{id})" />
        <rect x="6" y="6" width={W - 12} height={H - 12} rx="9" fill="none" stroke={shade(s.bg, -0.25)} stroke-width="2.5" />
        {#each SLOTS as { x, y }}
            <rect x={x - SLOT_W / 2} y={y - SLOT_H / 2} width={SLOT_W} height={SLOT_H} rx={SLOT_H / 2} fill="rgba(0,0,0,.5)" />
        {/each}

        {#if s.header_style === "script"}
            <text x={W / 2} y="40" text-anchor="middle" fill={s.header} font-family={FONTS.script} font-style="italic" font-size="30"
                textLength={l.header.length > 11 ? 160 : null} lengthAdjust="spacingAndGlyphs">{l.header}</text>
        {:else}
            <text x={W / 2} y="40" text-anchor="middle" fill={s.header} font-family={FONTS.block} font-weight="600" font-size="22"
                letter-spacing="1.5" textLength={l.header.length > 12 ? 160 : null} lengthAdjust="spacingAndGlyphs">{l.header.toUpperCase()}</text>
        {/if}

        <text x={W / 2} y="112" text-anchor="middle" fill={s.text} font-family={FONTS.block} font-weight="600" font-size={l.size}
            textLength={l.squeeze} lengthAdjust="spacingAndGlyphs" filter="url(#emboss-{id})">{l.text}</text>

        {#if l.caption}
            <text x={W / 2} y="137" text-anchor="middle" fill={s.header} font-family={FONTS.block} font-weight="500" font-size="11"
                textLength={l.caption.length > 24 ? 120 : null} lengthAdjust="spacingAndGlyphs">{l.caption}</text>
        {/if}
    {/if}

</svg>
