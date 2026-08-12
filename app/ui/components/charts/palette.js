// categorical slots, validated on the white #ffffff surface (light).
// three of them sit under 3:1 contrast, so every chart that uses them has a legend and values in text.
export const SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]

export const STATUS_SERIES = [
    { key: "denied", label: "Denied", color: SERIES[0] },
    { key: "banned", label: "Do not issue", color: SERIES[1] },
    { key: "approved", label: "Approved", color: SERIES[2] },
    { key: "recalled", label: "Recalled", color: SERIES[3] },
]

// sequential blue, light to dark
export const RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
