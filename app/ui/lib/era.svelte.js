// one setting for the whole site: draw every plate as it was issued, or as of a chosen year
const KEY = "plate-year"

function saved() {
    try {
        const v = Number(localStorage.getItem(KEY))
        return v || null
    } catch {
        return null
    }
}

export const plateEra = $state({ year: typeof window === "undefined" ? null : saved() })

export function setPlateYear(year) {
    plateEra.year = year || null
    try {
        if (plateEra.year) localStorage.setItem(KEY, String(plateEra.year))
        else localStorage.removeItem(KEY)
    } catch {}
}
