import { page } from "./state.svelte.js"
import { visit } from "./router.js"

class Form {
    data = $state({})
    errors = $state({})
    processing = $state(false)
    wasSuccessful = $state(false)
    recentlySuccessful = $state(false)
    #defaults
    #timer

    constructor(initial) {
        this.#defaults = structuredClone(initial)
        this.data = structuredClone(initial)
    }

    get isDirty() {
        return JSON.stringify($state.snapshot(this.data)) !== JSON.stringify(this.#defaults)
    }

    get hasErrors() {
        return Object.keys(this.errors).length > 0
    }

    reset(...fields) {
        const fresh = structuredClone(this.#defaults)
        if (!fields.length) this.data = fresh
        else for (const f of fields) this.data[f] = fresh[f]
    }

    clearErrors(...fields) {
        if (!fields.length) this.errors = {}
        else for (const f of fields) delete this.errors[f]
    }

    submit(method, url, options = {}) {
        this.processing = true
        this.wasSuccessful = false
        return visit(url, {
            preserveScroll: true,
            preserveState: true,
            ...options,
            method,
            data: $state.snapshot(this.data),
            onSuccess: next => {
                this.errors = {}
                this.wasSuccessful = true
                this.recentlySuccessful = true
                clearTimeout(this.#timer)
                this.#timer = setTimeout(() => (this.recentlySuccessful = false), 2000)
                options.onSuccess?.(next)
            },
            onError: errors => {
                this.errors = errors
                options.onError?.(errors)
            },
            onFinish: () => {
                this.processing = false
                options.onFinish?.()
            },
        })
    }

    get(url, o) { return this.submit("get", url, o) }
    post(url, o) { return this.submit("post", url, o) }
    put(url, o) { return this.submit("put", url, o) }
    patch(url, o) { return this.submit("patch", url, o) }
    delete(url, o) { return this.submit("delete", url, o) }
}

export function useForm(initial = {}) {
    return new Form(initial)
}

export function old(field, fallback = "") {
    return page.props?.flash?.old?.[field] ?? fallback
}
