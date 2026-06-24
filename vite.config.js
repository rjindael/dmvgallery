import { defineConfig } from "vite"
import { svelte, vitePreprocess } from "@sveltejs/vite-plugin-svelte"
import tailwindcss from "@tailwindcss/vite"
import { fileURLToPath } from "node:url"
import fs from "node:fs"
import path from "node:path"

const root = fileURLToPath(new URL(".", import.meta.url))
const hotFile = path.join(root, "app/static/hot")

// lets the python side know the dev server is up so it serves HMR tags
function circusHot() {
    return {
        name: "circus-hot",
        configureServer(server) {
            server.httpServer?.once("listening", () => {
                const { port } = server.httpServer.address()
                const host = server.config.server.hmr?.host || "localhost"
                fs.mkdirSync(path.dirname(hotFile), { recursive: true })
                fs.writeFileSync(hotFile, `http://${host}:${port}`)
            })
            const clean = () => fs.rmSync(hotFile, { force: true })
            process.on("exit", clean)
            process.on("SIGINT", () => process.exit())
            process.on("SIGTERM", () => process.exit())
        },
    }
}

export default defineConfig({
    plugins: [tailwindcss(), svelte({ preprocess: vitePreprocess() }), circusHot()],
    root: "app/ui",
    base: "/static/build/",
    resolve: {
        alias: {
            circus: path.join(root, "srv/ui/index.js"),
        },
    },
    build: {
        outDir: "../static/build",
        emptyOutDir: true,
        manifest: true,
        // three.js is one big chunk, it only loads on the 3d pages
        chunkSizeWarningLimit: 600,
        rollupOptions: {
            input: "app/ui/app.js",
        },
    },
    server: {
        host: process.env.VITE_HOST || "localhost",
        port: 5173,
        strictPort: true,
        cors: true,
        origin: process.env.VITE_ORIGIN || "http://localhost:5173",
        hmr: {
            host: process.env.VITE_HMR_HOST || "localhost",
        },
        fs: {
            allow: [root],
        },
    },
})
