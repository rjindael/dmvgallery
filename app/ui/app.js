import "./app.css"
import { createApp } from "circus"
import Layout from "./layouts/Layout.svelte"

const pages = import.meta.glob("./pages/**/*.svelte")

createApp({
    resolve: name => pages[`./pages/${name}.svelte`]?.(),
    layout: Layout,
})
