import { page, navigation } from "./state.svelte.js"
import * as progress from "./progress.js"

let resolveComponent = null
let swapHook = null
let controller = null
const prefetched = new Map()
const PREFETCH_TTL = 30_000

export function setup(resolve, onSwap) {
    resolveComponent = resolve
    swapHook = onSwap
}

function hasFiles(data) {
    if (!data || typeof data !== "object") return false
    return Object.values(data).some(v => v instanceof File || v instanceof Blob || v instanceof FileList ||
        (Array.isArray(v) && v.some(x => x instanceof File)))
}

function toFormData(data) {
    const fd = new FormData()
    for (const [k, v] of Object.entries(data)) {
        if (v instanceof FileList) {
            for (const f of v) fd.append(k, f)
        } else if (Array.isArray(v)) {
            v.forEach(x => fd.append(k, x))
        } else if (v !== undefined && v !== null) {
            fd.append(k, v instanceof Blob ? v : String(v))
        }
    }
    return fd
}

function buildUrl(url, data) {
    const u = new URL(url, window.location.href)
    if (data) {
        for (const [k, v] of Object.entries(data)) {
            if (v === undefined || v === null || v === "") u.searchParams.delete(k)
            else u.searchParams.set(k, v)
        }
    }
    return u
}

// only our own origin gets fetched with circus headers (and the csrf token); anything else is a plain navigation
const sameOrigin = url => new URL(url, window.location.href).origin === window.location.origin
const httpUrl = url => {
    try {
        return ["http:", "https:"].includes(new URL(url, window.location.href).protocol)
    } catch {
        return false
    }
}

function headers(extra = {}) {
    return {
        "X-Circus": "true",
        "X-Circus-Version": page.version,
        "X-Requested-With": "XMLHttpRequest",
        Accept: "text/html, application/xhtml+xml",
        ...(page.props?.csrf_token ? { "X-CSRF-Token": page.props.csrf_token } : {}),
        ...extra,
    }
}

async function request(url, { method = "get", data, only = [], signal, headers: extra = {} }) {
    if (!sameOrigin(url)) throw new Error(`circus: won't fetch ${url} from another origin`)
    method = method.toLowerCase()
    const init = { method: method.toUpperCase(), headers: headers(extra), signal, credentials: "same-origin" }
    if (only.length) {
        init.headers["X-Circus-Partial-Data"] = only.join(",")
        init.headers["X-Circus-Partial-Component"] = page.component
    }
    let target = new URL(url, window.location.href)
    if (method === "get") {
        target = buildUrl(url, data)
    } else if (data) {
        if (hasFiles(data)) {
            init.body = toFormData(data)
        } else {
            init.body = JSON.stringify(data)
            init.headers["Content-Type"] = "application/json"
        }
    }
    return fetch(target, init)
}

function showHtml(html) {
    const overlay = document.createElement("div")
    Object.assign(overlay.style, {
        position: "fixed", inset: "0", background: "rgba(0,0,0,.6)", zIndex: "99999", padding: "40px",
    })
    const frame = document.createElement("iframe")
    Object.assign(frame.style, { width: "100%", height: "100%", border: "0", borderRadius: "8px", background: "#fff" })
    // sandboxed with no permissions: whatever the html is, its scripts don't run as us
    frame.sandbox = ""
    frame.srcdoc = html
    overlay.appendChild(frame)
    overlay.addEventListener("click", () => overlay.remove())
    document.body.appendChild(overlay)
}

export async function swap(next, options = {}) {
    const { replace = false, preserveScroll = false, preserveState = false, push = true } = options
    const component = await resolveComponent(next.component)
    if (options.stale?.()) return  // a newer navigation started while this one was loading
    if (!preserveState || next.component !== page.component) {
        swapHook?.(component, next)
    } else {
        swapHook?.(component, next, true)
    }
    if (next.props && page.component === next.component && (preserveState || options.only?.length)) {
        // partial reloads only carry the keys asked for, keep everything else
        Object.assign(page.props, next.props)
    } else {
        page.props = next.props
    }
    page.component = next.component
    page.url = next.url
    page.version = next.version
    page.head = next.head || {}
    applyHead()

    if (push) {
        // the merged props, not just this response's: a partial reload only carries the keys it asked for
        const state = { circus: true, page: JSON.parse(JSON.stringify({ ...next, props: page.props })) }
        if (replace || next.url === window.location.pathname + window.location.search) {
            history.replaceState(state, "", next.url)
        } else {
            history.pushState(state, "", next.url)
        }
    }
    if (!preserveScroll) {
        const hash = new URL(next.url, window.location.href).hash
        const target = hash && document.getElementById(hash.slice(1))
        if (target) target.scrollIntoView()
        else window.scrollTo(0, 0)
    }
}

function applyHead() {
    const name = page.props?.app?.name
    const title = page.head?.title
    document.title = title ? (name ? `${title} · ${name}` : title) : (name || document.title)
}

export async function visit(url, options = {}) {
    const { method = "get", onStart, onSuccess, onError, onFinish } = options
    if (!sameOrigin(url)) {
        // somewhere else entirely: let the browser go there like a normal link
        if (method === "get" && httpUrl(url)) window.location.href = new URL(url, window.location.href).href
        return
    }
    controller?.abort()
    controller = new AbortController()
    const mine = controller
    const stale = () => controller !== mine
    navigation.active = true
    navigation.url = url
    progress.start()
    onStart?.()

    try {
        let res
        const key = buildUrl(url, options.data).href
        const cached = method === "get" && !options.only?.length ? prefetched.get(key) : null
        if (method !== "get") {
            // anything we prefetched may be stale after a write
            prefetched.clear()
        }
        prefetched.delete(key)
        let usable = null
        if (cached && Date.now() - cached.at < PREFETCH_TTL) {
            try {
                usable = (await cached.promise).clone()
            } catch {
                usable = null
            }
        }
        if (usable) {
            res = usable
        } else {
            res = await request(url, { ...options, signal: controller.signal })
        }

        if (stale()) return
        if (res.status === 409 && res.headers.get("X-Circus-Location")) {
            const to = res.headers.get("X-Circus-Location")
            if (httpUrl(to)) window.location.href = new URL(to, window.location.href).href
            return
        }
        if (res.url && !sameOrigin(res.url)) {
            // a redirect took us off site: go there for real instead of rendering it inside the app
            window.location.href = res.url
            return
        }
        if (res.headers.get("X-Circus") === "true") {
            const next = await res.json()
            if (stale()) return
            await swap(next, { ...options, stale })
            if (stale()) return
            const errors = next.props?.errors || {}
            if (Object.keys(errors).length) onError?.(errors)
            else onSuccess?.(next)
            return next
        }
        if (res.status === 422) {
            const body = await res.json()
            page.props = { ...page.props, errors: Object.fromEntries(Object.entries(body.errors || {}).map(([k, v]) => [k, v[0]])) }
            onError?.(page.props.errors)
            return
        }
        const text = await res.text()
        if (stale()) return
        if (method === "get" && res.ok) {
            window.location.href = res.url
        } else {
            showHtml(text)
        }
    } catch (e) {
        if (e.name !== "AbortError") throw e
    } finally {
        // only the latest navigation gets to say loading is over
        if (!stale()) {
            navigation.active = false
            navigation.url = null
            progress.done()
        }
        onFinish?.()
    }
}

export function prefetch(url) {
    if (!sameOrigin(url)) return
    // drop expired ones so hovering around a big site doesn't keep every response in memory
    for (const [k, v] of prefetched) if (Date.now() - v.at > PREFETCH_TTL) prefetched.delete(k)
    const key = new URL(url, window.location.href).href
    const hit = prefetched.get(key)
    if (hit && Date.now() - hit.at < PREFETCH_TTL) return
    const promise = request(url, { headers: { "X-Circus-Prefetch": "1" } })
    promise.catch(() => prefetched.delete(key))
    prefetched.set(key, { at: Date.now(), promise })
}

export const router = {
    visit,
    prefetch,
    get: (url, data, opts = {}) => visit(url, { ...opts, method: "get", data }),
    post: (url, data, opts = {}) => visit(url, { ...opts, method: "post", data }),
    put: (url, data, opts = {}) => visit(url, { ...opts, method: "put", data }),
    patch: (url, data, opts = {}) => visit(url, { ...opts, method: "patch", data }),
    delete: (url, opts = {}) => visit(url, { ...opts, method: "delete" }),
    reload: (opts = {}) => visit(window.location.pathname + window.location.search, {
        preserveScroll: true, preserveState: true, replace: true, ...opts,
    }),
}

export function listen() {
    window.addEventListener("popstate", async event => {
        if (event.state?.circus) {
            await swap(event.state.page, { push: false, preserveScroll: true })
        } else {
            window.location.reload()
        }
    })
}

function shouldIntercept(event, a) {
    return !(
        event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
        event.shiftKey || event.altKey || a.target === "_blank" || a.hasAttribute("download") ||
        a.origin !== window.location.origin || a.dataset.native !== undefined
    )
}

/** use:link on any <a> to navigate without a full reload */
export function link(node, opts = {}) {
    let options = opts
    function click(event) {
        if (!shouldIntercept(event, node)) return
        event.preventDefault()
        visit(node.href, options)
    }
    function hover() {
        if (options.prefetch !== false) prefetch(node.href)
    }
    node.addEventListener("click", click)
    node.addEventListener("mouseenter", hover)
    node.addEventListener("touchstart", hover, { passive: true })
    return {
        update(next) { options = next || {} },
        destroy() {
            node.removeEventListener("click", click)
            node.removeEventListener("mouseenter", hover)
            node.removeEventListener("touchstart", hover)
        },
    }
}
