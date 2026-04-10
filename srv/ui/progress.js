let bar = null
let timer = null
let trickle = null
let width = 0

function el() {
    if (bar) return bar
    bar = document.createElement("div")
    Object.assign(bar.style, {
        position: "fixed",
        top: "0",
        left: "0",
        height: "2px",
        width: "0",
        zIndex: "9999",
        background: "var(--circus-progress, #e11d48)",
        boxShadow: "0 0 8px var(--circus-progress, #e11d48)",
        transition: "width 200ms ease, opacity 300ms ease",
        opacity: "0",
        pointerEvents: "none",
    })
    document.body.appendChild(bar)
    return bar
}

function set(n) {
    width = n
    el().style.width = `${n * 100}%`
}

export function start(delay = 180) {
    clearTimeout(timer)
    timer = setTimeout(() => {
        el().style.opacity = "1"
        set(0.08)
        clearInterval(trickle)
        trickle = setInterval(() => set(width + (0.9 - width) * 0.08), 200)
    }, delay)
}

export function done() {
    clearTimeout(timer)
    clearInterval(trickle)
    if (!bar || bar.style.opacity === "0") return
    set(1)
    setTimeout(() => {
        bar.style.opacity = "0"
        setTimeout(() => set(0), 300)
    }, 150)
}
