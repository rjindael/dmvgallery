import { mount } from "svelte"
import App from "./App.svelte"
import { page } from "./state.svelte.js"
import { setup, listen, swap } from "./router.js"

export { page, navigation } from "./state.svelte.js"
export { router, link, visit, prefetch } from "./router.js"
export { useForm } from "./form.svelte.js"
export { default as Link } from "./Link.svelte"
export { default as Pagination } from "./Pagination.svelte"

/**
 * createApp({
 *     resolve: name => import.meta.glob("./pages/**\/*.svelte")[`./pages/${name}.svelte`](),
 *     layout: Layout,
 * })
 */
export async function createApp({ resolve, layout = null, target = "#app", setup: onSetup } = {}) {
    const el = typeof target === "string" ? document.querySelector(target) : target
    const initial = JSON.parse(el.dataset.page)
    delete el.dataset.page

    const cache = new Map()
    const load = async name => {
        if (!cache.has(name)) {
            const mod = await resolve(name)
            if (!mod) throw new Error(`circus: page "${name}" not found in app/ui/pages`)
            cache.set(name, mod)
        }
        return cache.get(name)
    }

    let onSwap = null
    setup(load, (mod, next, keep) => onSwap?.(mod, next, keep))

    Object.assign(page, initial)
    const mod = await load(initial.component)
    history.replaceState({ circus: true, page: initial }, "", initial.url + window.location.hash)
    listen()

    const app = mount(App, {
        target: el,
        props: {
            initial: mod,
            defaultLayout: layout,
            register: fn => (onSwap = fn),
        },
    })
    onSetup?.(app)
    return app
}

export { swap }
