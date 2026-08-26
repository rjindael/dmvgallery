// categorical slots. the actual colors live in app.css, one set validated against
// the light surface and one against the dark. a few sit under 3:1 contrast, so every
// chart that uses them also has a legend and the values in text.
export const SERIES = ["var(--color-series-1)", "var(--color-series-2)", "var(--color-series-3)", "var(--color-series-4)"]

export const STATUS_SERIES = [
    { key: "denied", label: "Denied", color: SERIES[0] },
    { key: "banned", label: "Banned", color: SERIES[1] },
    { key: "approved", label: "Approved", color: SERIES[2] },
    { key: "recalled", label: "Recalled", color: SERIES[3] },
]

// sequential blue, near zero = closest to the surface. dark mode runs it backwards
export const RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
